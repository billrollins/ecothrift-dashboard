"""The Auctions page (rebuilt 2026-12-24 on Bill's order): every live lot, what it sells for, the most to bid, will it win.

- **Sells for** and **max**: ``lot_review`` (the manifest priced line by line, max landed at half of it, stretch at
  60%). A lot without a manifest gets a rough number from its title, marked rough, and never a "Bid".
- **Likely close** and **win chance at the max**: ``likely_close`` (similar closed lots, and the price now near the end).
- **Profit**: ``brings_in`` (what sells at its price at our sell-through, the rest at THE BINS' 30%) less the landed
  cost at the likely close; ``top_landed`` and ``top_profit`` are the same at his max (ours, until he sets one).
- **Shortlist**: the ``SHORT_SIZE`` best lots he could land for a normal amount (``SIZE_FITS``), by win chance x
  profit. Bigger trucks, small change, and lots with over a year of our sales of one category stay in All.

**Live** = open or closing, ends in the future, and on its seller's list (``last_listed_at``): in the newest search of
that seller, or missed for under ``MISSED``. A lot leaves the list when it is sold or pulled, and a Buy Now lot goes
in minutes, so that one is gone the first time it is missed. With no search for a while (calls switched off, B-Stock
refusing them) the last list stays for a day with the age of its prices, but its Buy Now lots only for ``LIVE_WITHIN``.
Costco shows its lots only to a signed-in buyer, so Dash
sees them once a round: they stay for a day, or until a newer look does not have them. A lot of his (watched or with a
max) stays until B-Stock says it closed: a late bid moves the end, so for ``PAST_END`` after the end Dash knew it is
still open (``closed`` is False) while ``price_now`` asks.

**Price:** the bid at the last search (``seen`` = when). The least B-Stock takes next stands in for it when there is no
price (no bid yet; Costco, whose price comes only with his login) and when the price is old news (``_passed``).
``next_bid`` = that least, while the price has not passed it; a closed lot takes none, but the newer figure still says
where it ended. No AI and no B-Stock call here: table math over what is stored, cached a minute.

Register: ``buying_auction`` (status, end_time, last_listed_at, retail, price, bids, pallets, city,
shipment type, Buy Now, shipping quote, max_bid, purchase_order), ``buying_lotreview``, ``buying_manifestrow`` (is
there one), ``buying_manifestrequest`` (Get manifest), ``buying_intakebid`` (his bids as B-Stock shows them),
``buying_shippingorigin`` (miles). Fill-ins: no retail and no manifest = no number; no freight = no max; inside a
Buy Now window the Buy Now price is the price (a flag says so while it is not known).
"""

from __future__ import annotations

import math
import re
from datetime import timedelta
from typing import Any
from uuid import uuid4

from django.core.cache import cache
from django.db.models import Exists, Max, OuterRef, Q, QuerySet, Subquery
from django.utils import timezone

from apps.buying.models import Auction, IntakeBid, LotReview, ManifestRequest, ManifestRow, ShippingOrigin, WatchlistEntry
from apps.buying.services import likely_close, lot_review
from apps.buying.services.lot_review import units_from_title
from apps.buying.services.shipping_formula import city_from_text, city_slug, estimate_for_auction, get_shipping_formula

LIVE_WITHIN = timedelta(hours=3)
KEPT_WITHIN = timedelta(hours=24)
MISSED = timedelta(minutes=30)
BUY_NOW_MISSED = timedelta(minutes=1)
ENDED_SHOWN = timedelta(days=7)
PAST_END = timedelta(minutes=10)
OLD_PRICE = timedelta(minutes=25)
PAST_HIS_MAX = 1.2
OPEN = (Auction.STATUS_OPEN, Auction.STATUS_CLOSING)
CACHE_KEY = 'buying:live-lots:v6'
GEN_KEY = 'buying:live-lots:gen'
CACHE_SECONDS = 60
VERDICT_ORDER = (
    lot_review.BID, lot_review.STRETCH, lot_review.CHECK, lot_review.NO_MATH, lot_review.OVER, lot_review.PASS,
)
# What he lands lots for: his purchase orders since May 2026 run from about $500 to $24,000, most under $12,000.
SIZE_FITS = (300, 15_000)
SHORT_SIZE = 25
SHORT_MIN_WIN = 0.2
SHORT_MAX_WEEKS = 52
WIN_UNKNOWN = 0.5

_RETAIL_RE = re.compile(r',?\s*(?:Est\.\s*)?Ext\.?\s*Retail\s*\$[\d,]+(?:\.\d+)?', re.I)
_CITY_RE = re.compile(r",\s*[A-Z][A-Za-z .'-]+,\s*[A-Z]{2}\s*$")
_CONDITION_RE = re.compile(
    r',?\s*\b(?:Used\s*-\s*(?:Good|Fair)|Like New|Brand New|New|Salvage|Mixed|Scratch (?:&|and) Dent)(?:\s+Condition)?\b(?=\s*(?:,|$))', re.I)


def short_title(title: str) -> str:
    """The B-Stock title without what the row already shows (retail, units, city) or we never use (condition)."""
    t = _CITY_RE.sub('', title or '')
    t = _RETAIL_RE.sub('', t)
    t = lot_review._UNITS_RE.sub('', t)
    t = _CONDITION_RE.sub('', t)
    return re.sub(r'\s{2,}', ' ', t).strip(' ,')


def condition_words(text: str | None) -> str:
    """The listing's condition: "['Used Good']" is "Used Good". Salvage is a flag of its own (``lot_review.verdict``)."""
    parts = [p.strip() for p in re.sub(r"[\[\]'\"]", '', text or '').split(',')]
    return ', '.join(p for p in parts if p and p.lower() not in ('unspecified', 'salvage'))


def _r(x: float | None) -> float | None:
    return None if x is None else round(float(x), 2)


def _freight(a: Auction, miles: dict[str, int], formula: dict) -> tuple[float | None, str]:
    if a.shipping_override is not None:
        return float(a.shipping_override), 'yours'
    if a.shipping_quote is not None:
        return float(a.shipping_quote), 'quote'
    city = (a.origin_city or '').strip() or city_from_text(a.title)
    if not a.pallet_count or not city:
        return None, ''
    a.origin_city = city  # in memory only
    est = estimate_for_auction(a, origin_miles=miles, formula=formula)
    return (float(est['amount']), 'estimate') if est else (None, '')


def _on_the_list(now) -> tuple[Q, Q]:
    """What each seller's newest look still showed, and what a newer look no longer had (see **Live** above)."""
    looks = (
        Auction.objects.filter(last_listed_at__gte=now - KEPT_WITHIN).order_by()
        .values_list('marketplace_id', 'marketplace__requires_login').annotate(Max('last_listed_at'))
    )
    on, gone = Q(pk__in=[]), Q(pk__in=[])
    for seller, signed_in, newest in looks:
        if signed_in:
            on |= Q(marketplace_id=seller, last_listed_at__gte=max(now - KEPT_WITHIN, newest - LIVE_WITHIN))
            gone |= Q(marketplace_id=seller, last_listed_at__lt=newest - LIVE_WITHIN)
            continue
        seen = Q(marketplace_id=seller, last_listed_at__gte=newest - MISSED)
        sold = Q(buy_now_ends_at__gt=now, buy_now_price__isnull=False, last_listed_at__lt=newest - BUY_NOW_MISSED)
        on |= seen & ~(sold | Q(buy_now_ends_at__gt=now, last_listed_at__lt=now - LIVE_WITHIN))
        gone |= Q(marketplace_id=seller) & (Q(last_listed_at__lt=newest - MISSED) | sold)
    return on, gone


def live_queryset() -> QuerySet[Auction]:
    now = timezone.now()
    his = (Q(max_bid__isnull=False) | Q(watchlist_entry__isnull=False)) & ~Q(watchlist_entry__status=WatchlistEntry.STATUS_PASSED)
    return Auction.objects.filter(
        _on_the_list(now)[0] | his,
        Q(end_time__gt=now) | (his & Q(end_time__gt=now - PAST_END)),
        status__in=OPEN,
        archived_at__isnull=True,
        marketplace__is_active=True,
    ).select_related('marketplace')


def is_closed(a: Auction, now) -> bool:
    """B-Stock said so, or the end is ``PAST_END`` behind us."""
    return a.status not in OPEN or bool(a.end_time and a.end_time <= now - PAST_END)


def is_contract(a: Auction) -> bool:
    return (a.listing_type or '').strip().upper() == Auction.LISTING_TYPE_CONTRACT


def _annotated(qs: QuerySet[Auction]) -> list[Auction]:
    return list(qs.select_related('marketplace', 'purchase_order', 'outcome').annotate(
        has_rows=Exists(ManifestRow.objects.filter(auction_id=OuterRef('pk'))),
        watch=Subquery(WatchlistEntry.objects.filter(auction_id=OuterRef('pk')).values('status')[:1]),
    ).order_by('end_time', 'pk'))


def rows_for(lots: list[Auction]) -> list[dict[str, Any]]:
    """The page's row for each lot (from ``_annotated``). A few set queries, whatever the count."""
    now = timezone.now()
    ids = [a.pk for a in lots]
    requests = {
        r.auction_id: r.status for r in ManifestRequest.objects.filter(auction_id__in=ids).order_by('requested_at')
    }
    reviews = {r.auction_id: r for r in LotReview.objects.filter(auction_id__in=ids).defer('lines')}
    ext = {a.external_id for a in lots if a.external_id}
    bids = {b.listing_id: b for b in IntakeBid.objects.filter(listing_id__in=ext)}
    slugs = {city_slug((a.origin_city or '').strip() or city_from_text(a.title) or '') for a in lots}
    miles = dict(ShippingOrigin.objects.filter(slug__in=slugs, miles__isnull=False).values_list('slug', 'miles'))
    formula = get_shipping_formula()
    rates = lot_review.load_rates() if lots else lot_review.Rates()
    return [_row(a, now, requests.get(a.pk), reviews.get(a.pk), bids.get(a.external_id), miles, formula, rates) for a in lots]


def _next_bid(a: Auction) -> float | None:
    """The least B-Stock said it takes. None when we never asked, or the price has passed it since."""
    if a.next_bid is None:
        return None
    return float(a.next_bid) if a.current_price is None or a.next_bid > a.current_price else None


def _one_bid(price: float) -> float:
    """The most one bid adds, with room to spare: B-Stock's steps are $25, $50 and $100 (60 days of its prices, 2026-12)."""
    return max(100.0, price * 0.05)


def _passed(a: Auction, price: float, least: float) -> bool:
    """The price is old news: read well before the least next bid, or more than one bid under it."""
    listed, told = a.last_listed_at, a.next_bid_at
    if told is None or (listed is not None and told <= listed):
        return False
    return listed is None or told - listed > OLD_PRICE or least - price > _one_bid(price)


def _price_now(a: Auction, now) -> tuple[float | None, float | None, Any]:
    """(price, least next bid, when read). With no price, or one that is old news, the least next bid is the price: it is
    what he has to beat. A fresh price stays, because he may be the one who bid it."""
    price = float(a.current_price) if a.current_price is not None else None
    least = _next_bid(a)
    takes = None if is_closed(a, now) else least
    if least is not None and (price is None or _passed(a, price, least)):
        return least, takes, max((at for at in (a.last_listed_at, a.next_bid_at) if at), default=None)
    return price, takes, a.last_listed_at


def price_of(a: Auction) -> float | None:
    """The price the page shows for this lot."""
    return _price_now(a, timezone.now())[0]


def _odds(a: Auction, review: LotReview | None, now, price: float | None) -> list[tuple[float, float]]:
    """What this lot will likely close at: dollars and weights."""
    return likely_close.points(
        review.closes if review is not None else [],
        retail=float(a.total_retail_value) if a.total_retail_value else None,
        price=price,
        bids=a.bid_count or 0,
        hours_left=max((a.end_time - now).total_seconds() / 3600, 0.0) if a.end_time else 24.0,
    )


def _likely(a: Auction, review: LotReview | None, now, price: float | None, top: float | None) -> dict[str, Any] | None:
    """``likely_close.outlook`` in two figures: nobody can say 2,347. Never under the price."""
    out = likely_close.outlook(_odds(a, review, now, price), price=price, max_bid=top)
    if out is None:
        return None
    return {**out, **{k: max(_two_figures(out[k]), price or 0.0) for k in ('low', 'mid', 'high')}}


def _two_figures(value: float) -> float:
    if value <= 0:
        return 0.0
    step = 10 ** max(math.floor(math.log10(value)) - 1, 0)
    return float(round(value / step) * step)


def _result(
    a: Auction, bid: IntakeBid | None, my_max: float | None, stretch: float | None, price: float | None, closed: bool,
) -> str:
    """'won', 'lost' or '': the order, what he recorded, what B-Stock showed him, else a close well over his max and the
    stretch (he may go a bit past his max at the end). In between it asks."""
    if a.purchase_order_id:
        return 'won'
    outcome = getattr(a, 'outcome', None)
    if outcome is not None:
        return 'won' if outcome.win else 'lost'
    if bid is not None and bid.result not in ('', IntakeBid.RESULT_OPEN):
        return bid.result
    if not closed or my_max is None or price is None or a.status == Auction.STATUS_CANCELLED:
        return ''
    # The least next bid is one bid over the last one, and that one may be his.
    last = price if a.current_price is not None and price == float(a.current_price) else price - _one_bid(price)
    return 'lost' if last > max(my_max * PAST_HIS_MAX, stretch or 0) else ''


def _row(a: Auction, now, request_status, review, bid, miles, formula, rates) -> dict[str, Any]:
    slug = a.marketplace.slug
    closed = is_closed(a, now)
    window = not closed and a.buy_now_ends_at is not None and a.buy_now_ends_at > now
    buy_now = bool(window and a.buy_now_price)
    bid_price, next_bid, seen = _price_now(a, now)
    price = bid_price
    if buy_now:
        price, next_bid, seen = float(a.buy_now_price), None, a.last_listed_at
    passed = a.watch == WatchlistEntry.STATUS_PASSED
    summary = review.summary if a.has_rows and lot_review.is_current(a, review) else None
    if summary:
        retail, sells, cats = summary['retail'], summary['sells_for'], summary['categories']
    else:
        summary = None
        guess = lot_review.rough(a, rates)
        retail, sells, cats = guess['retail'] or None, guess['sells_for'], guess['categories']
    freight, freight_basis = _freight(a, miles, formula)
    m = lot_review.money(slug, sells, freight, price)
    verdict, flags = lot_review.verdict(a, summary, m, next_bid or price)
    my_max = float(a.max_bid) if a.max_bid is not None else (float(bid.max_bid) if bid and bid.max_bid else None)
    mine = not passed and (bool(a.watch) or my_max is not None)
    moves = lot_review.brings_in(slug, cats, rates)
    top = my_max if my_max is not None else m['max']
    likely = None if closed or buy_now else _likely(a, review, now, bid_price, top)
    # What winning it would likely cost: the Buy Now price, else the likely close, not over the max, not under the price.
    expected = price if buy_now else (min(likely['mid'], top) if likely and top is not None else top)
    if expected and price:
        expected = max(expected, price)

    def result(bid):
        landed = lot_review.landed_cost(slug, bid, freight) if bid and freight is not None else None
        return landed, (moves['total'] - landed if moves and landed is not None else None)

    landed, profit = result(expected)
    top_landed, top_profit = result(top)
    win = 1.0 if buy_now else (likely['win'] if likely and likely['win'] is not None else WIN_UNKNOWN)
    size = '' if landed is None else 'big' if landed > SIZE_FITS[1] else 'small' if landed < SIZE_FITS[0] else 'fits'
    flags = [*flags, *_shelf_flags(size, moves, cats, rates)]
    if window and not buy_now and not a.bid_count:
        flags.append({'tag': 'Buy now', 'text': 'Buy Now is open; its price is on B-Stock', 'tone': 'good'})
    return {
        'id': a.pk,
        'seller': a.marketplace.name,
        'seller_slug': slug,
        'title': a.title,
        'short_title': short_title(a.title),
        'units': (summary or {}).get('units') or units_from_title(a.title),
        'url': a.url,
        'pallets': a.pallet_count,
        'truckload': (a.shipment_type or '').strip().lower() == 'truckload',
        'city': (a.origin_city or '').strip() or city_from_text(a.title) or '',
        'condition': condition_words(a.condition_summary),
        'ends': a.end_time.isoformat() if a.end_time else None,
        'closed': closed,
        'cancelled': a.status == Auction.STATUS_CANCELLED,
        'seen': seen.isoformat() if seen else None,
        'retail': _r(retail),
        'price': _r(price),
        'next_bid': _r(next_bid),
        'buy_now': buy_now,
        'buy_now_ends': a.buy_now_ends_at.isoformat() if buy_now else None,
        'bids': a.bid_count or 0,
        'manifest': 'yes' if a.has_rows else (request_status or 'none'),
        'can_pull': bool((a.lot_id or '').strip()) and not a.manifest_pull_blocked,
        'passed': passed,
        'mine': mine,
        'my_max': _r(my_max),
        'notes': a.buyer_notes or '',
        'result': _result(a, bid, my_max, m['stretch'], bid_price, closed),
        'po': {'id': a.purchase_order_id, 'number': a.purchase_order.order_number} if a.purchase_order_id else None,
        'rough': summary is None,
        'sells_for': _r(sells),
        'categories': _with_short(cats[:4]),
        'brings': moves['total'] if moves else None,
        'at_price': moves['at_price'] if moves else None,
        'moves': moves['moves'] if moves else None,
        'weeks': moves['weeks'] if moves else None,
        'freight': _r(freight),
        'freight_basis': freight_basis,
        'max': m['max'],
        'stretch': m['stretch'],
        'max_landed_pct': round(m['landed_at_max'] / retail, 4) if m['max'] and m['landed_at_max'] and retail else None,
        'likely': likely,
        'landed': _r(landed),
        'profit': _r(profit),
        'top_landed': _r(top_landed),
        'top_profit': _r(top_profit),
        'size': size,
        'score': round(win * profit, 2) if profit is not None else 0.0,
        'short': False,  # ``build`` picks the shortlist
        'verdict': verdict,
        'flags': flags,
        'reviewed_at': review.reviewed_at.isoformat() if summary is not None and review.reviewed_at else None,
    }


def _with_short(cats: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{**c, 'short': lot_review.CATEGORY_SHORT.get(c['name'], c['name'])} for c in cats]


def _shelf_flags(size: str, moves: dict[str, Any] | None, cats: list[dict[str, Any]], rates) -> list[dict[str, str]]:
    """Size, volume against our weekly sales, and a category we are low on."""
    out = []
    if size == 'big':
        out.append({'tag': 'Big', 'text': f'Lands over ${SIZE_FITS[1]:,}', 'tone': 'warn'})
    if moves and moves['weeks'] >= lot_review.VOLUME_WARN_WEEKS:
        short = lot_review.CATEGORY_SHORT.get(moves['weeks_in'], moves['weeks_in'])
        out.append({
            'tag': f"{moves['weeks']:.0f} wk {short}", 'tone': 'info',  # his to weigh in the window, not a warning in the list
            'text': f"{moves['weeks']:.0f} weeks of our {moves['weeks_in']} sales in one lot",
        })
    for c in cats:
        weeks = rates.weeks_on_shelf(c['name'])
        if c['share'] >= 0.3 and weeks is not None and weeks < lot_review.LOW_WEEKS:
            short = lot_review.CATEGORY_SHORT.get(c['name'], c['name'])
            out.append({'tag': f'Low on {short}', 'text': f"{weeks:.0f} weeks of {c['name']} left on the shelf", 'tone': 'good'})
    return out


def rank(row: dict[str, Any]) -> tuple:
    """Best first: what can be bid on now, then a size he buys, then the most expected money left. Passed lots last."""
    return (
        row['passed'],
        VERDICT_ORDER.index(row['verdict']) if row['verdict'] in (lot_review.OVER, lot_review.PASS, lot_review.NO_MATH) else 0,
        row['size'] != 'fits',
        -row['score'],
        row['ends'] or '',
    )


def can_be_short(row: dict[str, Any]) -> bool:
    win = (row['likely'] or {}).get('win')
    return (
        not row['passed'] and row['verdict'] in (lot_review.BID, lot_review.STRETCH, lot_review.CHECK)
        and row['size'] == 'fits' and row['score'] > 0 and (row['weeks'] or 0) <= SHORT_MAX_WEEKS
        and (row['buy_now'] or win is None or win >= SHORT_MIN_WIN)
    )


def build() -> dict[str, Any]:
    now = timezone.now()
    live = _annotated(live_queryset())
    rows = rows_for([a for a in live if not is_contract(a)])
    rows.sort(key=rank)
    left = SHORT_SIZE
    for row in rows:
        row['short'] = left > 0 and can_be_short(row)
        left -= row['short']
    ended = _annotated(
        Auction.objects.filter(Q(end_time__lte=now) | ~Q(status__in=OPEN), end_time__gt=now - ENDED_SHOWN)
        .exclude(max_bid__isnull=True, watchlist_entry__isnull=True, purchase_order__isnull=True)
        .exclude(watchlist_entry__status=WatchlistEntry.STATUS_PASSED, purchase_order__isnull=True, outcome__isnull=True)
        .exclude(pk__in=[a.pk for a in live])
    )
    # Sold or withdrawn before their end, not just unread for long: a page that still shows one says Closed.
    gone = Auction.objects.filter(
        _on_the_list(now)[1] | ~Q(status__in=OPEN), end_time__gt=now, last_listed_at__gte=now - KEPT_WITHIN,
    ).exclude(pk__in=[a.pk for a in live])
    last_listed = Auction.objects.filter(last_listed_at__isnull=False).order_by('-last_listed_at').values_list(
        'last_listed_at', flat=True
    ).first()
    return {
        'generated_at': now.isoformat(),
        'last_listed_at': last_listed.isoformat() if last_listed else None,
        'lots': rows,
        'ended': sorted(rows_for(ended), key=lambda r: r['ends'] or '', reverse=True),
        'gone': list(gone.values_list('pk', flat=True)),
        'contract_count': sum(1 for a in live if is_contract(a)),
        'categories': category_facts(rows),
    }


def category_facts(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """For the category filter: how many lots carry it, what we sell of it a week, how many weeks are on the shelf."""
    rates = lot_review.load_rates()
    out = []
    for name, short in lot_review.CATEGORY_SHORT.items():
        lots = sum(1 for r in rows if any(c['name'] == name and c['share'] >= 0.2 for c in r['categories']))
        week, _ = rates.units.get(name, (0.0, 0))
        weeks = rates.weeks_on_shelf(name)
        out.append({'name': name, 'short': short, 'lots': lots, 'week': round(week), 'weeks': None if weeks is None else round(weeks)})
    return sorted(out, key=lambda c: (c['weeks'] is None, c['weeks'] or 0))


def clear_cache() -> None:
    cache.set(GEN_KEY, uuid4().hex, None)
    cache.delete(CACHE_KEY)


def live_lots(*, use_cache: bool = True) -> dict[str, Any]:
    if use_cache:
        hit = cache.get(CACHE_KEY)
        if hit is not None:
            return hit
    gen = cache.get(GEN_KEY)
    out = build()
    if cache.get(GEN_KEY) == gen:  # else something changed while this was built: the next reader builds it again
        cache.set(CACHE_KEY, out, CACHE_SECONDS)
    return out


def manifests_wanted(*, use_cache: bool = False) -> list[dict[str, Any]]:
    """The lots whose manifest is worth getting, best first: his own, then the shortlist, then the rest by score."""
    soon = (timezone.now() + timedelta(minutes=20)).isoformat()
    rows = [
        r for r in live_lots(use_cache=use_cache)['lots']
        if r['manifest'] != 'yes' and not r['passed'] and (r['ends'] or '') > soon
        and (r['mine'] or r['verdict'] in (lot_review.CHECK, lot_review.NO_MATH))
    ]
    return sorted(rows, key=lambda r: (not r['mine'], not r['short'], r['size'] == 'big', -r['score']))


def lots_to_pull(limit: int, *, use_cache: bool = False) -> list[int]:
    """The wanted lots Dash can download the manifest of itself (with a live B-Stock login)."""
    return [r['id'] for r in manifests_wanted(use_cache=use_cache) if r['can_pull']][:limit]


def row_of(a: Auction) -> dict[str, Any]:
    """The page's row for one lot, whatever its state."""
    return rows_for(_annotated(Auction.objects.filter(pk=a.pk)))[0]


def lot_detail(a: Auction, *, lines: bool = True) -> dict[str, Any]:
    """
    One lot's window: its row, the money, every manifest line at what it should sell for (stored by ``review_lot``),
    what similar lots closed at (``closes``; ``similar`` = the lots themselves, newest first), and ``odds`` (each likely
    close with its weight): the chance any bid he types wins is the weight at or under it, never over ``WIN_CAP``.
    ``lines=False``: only what moves with the price.
    """
    [lot] = _annotated(Auction.objects.filter(pk=a.pk))
    pricing = False
    if lot.has_rows and not lot_review.is_priced(lot):
        lot_review.price_soon([lot.pk])
        pricing = True
    now = timezone.now()
    [row] = rows_for([lot])
    reviews = LotReview.objects.filter(auction=lot)
    review = (reviews if lines else reviews.defer('lines')).first()
    out = {
        'lot': row,
        'money': lot_review.money(lot.marketplace.slug, row['sells_for'], row['freight'], row['price']),
        'pricing': pricing,
        'odds': [] if row['buy_now'] else [[round(v, 2), round(w, 5)] for v, w in _odds(lot, review, now, row['price'])],
        'live': bool(lot.end_time) and not row['closed'],
    }
    if not lines:
        return out
    priced = lot.has_rows and lot_review.is_current(lot, review)
    retail = float(lot.total_retail_value) if lot.total_retail_value else None
    closes = review.closes if review is not None and len(review.closes) >= likely_close.MIN_CLOSES else []
    return {
        **out,
        'summary': {**review.summary, 'categories': _with_short(review.summary['categories'])} if priced else None,
        'lines': {'cols': lot_review.LINE_COLS, 'rows': review.lines if priced else []},
        'closes': [round(c * retail, 2) for c in closes] if retail else [],
        'similar': _similar(review) if closes else [],
    }


def _similar(review: LotReview) -> list[dict[str, Any]]:
    """The closed lots behind the likely close: what each was, and its close as a share of its retail."""
    share = dict(zip(review.close_ids, review.closes))
    lots = Auction.objects.filter(pk__in=share).only('title', 'total_retail_value', 'pallet_count', 'end_time').order_by('-end_time')
    return [
        {
            'id': a.pk, 'ended': a.end_time.isoformat(), 'title': short_title(a.title), 'pallets': a.pallet_count,
            'retail': _r(float(a.total_retail_value)), 'share': share[a.pk],
        }
        for a in lots if a.end_time and a.total_retail_value
    ]
