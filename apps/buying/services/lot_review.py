"""What a live lot is worth to us and the most to bid (Bill 2026-12-09 rule, Auctions redo 2026-12-24).

The rule, line by line on the manifest:

1. **Sells for** each: unit retail x what our own pieces of the same product brought in against their retail (2+
   sold, the last year first, never over 90%), else x what this seller's pieces in that category brought in over the
   last ``RATE_DAYS`` days (thin cells lean on the category at every seller, scaled to this seller). Brought in =
   ``sold_net``, after ThriftBucks. Backtest 2026-12-25: a product's own ratio misses by $0.18 to $0.20 per $1 sold,
   a category rate by $0.34 to $0.37.
2. **Depth:** the first 10 units of one product at that price; units 11 and up at 30% of it (they end in THE BINS).
   A Walmart line that is a case ("18 PC 3149 - NB BOOT", $305.64 each) counts its pieces.
3. **Landed cap** = the total x 0.5 (max), x 0.6 (stretch). Max bid = (cap / card fee - freight) / (1 + buyer fee),
   rounded down to $10. Fees are per seller.
4. **Brings in** (for profit and ranking, never for the max): the share of each category that sells at its price, the
   rest at 30% in THE BINS. That share is our sell-through, sold / (sold + on shelf), cut when the lot holds more than
   ``ROOM_WEEKS`` weeks of our sales of the category. Units 11 and up are in THE BINS already: they are cut once.

THE BINS sales are flushed stock at a tenth of retail, not prices: they are left out of every rate above, and in the
sell-through they count as not sold at the price (344 of our 2,365 sales of December 18 to 25, 2026).

With no manifest the total is ``rough``: retail x the title's category mix at the same rates x what depth left of our
own past trucks with that seller and retail per unit (``keep``). On 22 lots with both it was 1.05x the line-by-line
number (middle half 0.99 to 1.13). A rough lot never gets a "Bid": its verdict is "Check" (get the manifest). The
manifest's condition column is never used.

``review_lot`` stores the part that needs the manifest (``LotReview``); ``money`` and ``verdict`` are worked out on
every read from the price and freight now. No AI and no B-Stock call. Matching a manifest to our products takes
seconds to a minute, so ``review_lot`` runs in jobs and threads (``price_soon``), never inside a web request.

A line's category is the one Preprocessing would give it (``prep_steps.rules.category_by_rule`` on the seller's own
columns), so a lot reads the same before and after we buy it.

Register: buying_manifestrow (raw_data, title, upc, quantity, retail_value, matched_product), buying_auction (retail,
title, ai_category_estimates), inventory_item (sold_at, sold_net, sold_for, retail), inventory_product /
inventory_category / inventory_productprofile, inventory_purchaseorder / inventory_vendor (seller),
inventory_manifestrow (depth of past trucks), pos_binitem (what is or was in THE BINS). Fill-ins and flags: items with sold_for <= 0 or retail outside
$0.01-$9,999 are left out of the rates; sales of January to April 2026 carry a retail filled in from the price, one
reason the rates look back only ``RATE_DAYS`` days; a line with no retail and no sales is worth $0 and counted; a
manifest whose retail is over 25% off the listing is flagged (it may be another lot's).
"""
from __future__ import annotations

import logging
import math
import re
import threading
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta
from decimal import Decimal
from typing import Any, Iterable

from django.core.cache import cache
from django.db import close_old_connections, connection, connections, transaction
from django.db.models import Count
from django.utils import timezone

from apps.buying.models import Auction, LotReview, ManifestRow
from apps.buying.taxonomy_v1 import MIXED_LOTS_UNCATEGORIZED as MIXED
from apps.buying.taxonomy_v1 import TAXONOMY_V1_CATEGORY_NAMES

logger = logging.getLogger(__name__)

# seller slug -> (vendor code, buyer fee, card fee)
SELLER_TERMS: dict[str, tuple[str, float, float]] = {
    'target': ('TRGET', 0.05, 0.03),
    'walmart': ('WAL', 0.04, 0.0),
    'amazon': ('AMZ', 0.04, 0.0),
    'costco': ('CST', 0.03, 0.0),
    'homedepot': ('HMD', 0.05, 0.0),
    'wayfair': ('WFR', 0.05, 0.0),
}
DEFAULT_TERMS = ('', 0.05, 0.0)

MAX_SHARE = 0.5
STRETCH_SHARE = 0.6
KEEP_UNITS = 10
BIN_SHARE = 0.30
MIN_PRODUCT_SOLD = 2
PRODUCT_RETAIL_CAP = 0.9
MIN_RATE_SOLD = 50
RATE_DAYS = 120
PRODUCT_DAYS = 365
MOVES_DAYS = (60, 240)  # sell-through: pieces checked in this many days ago
WEEKLY_DAYS = 56
ROOM_WEEKS = 12
VOLUME_WARN_WEEKS = 8
LOW_WEEKS = 8
FALLBACK_MOVES = 0.58
LEAN = 150  # a seller x category cell leans on the category rate with the weight of this many sales
FALLBACK_RATE = 0.36
KEEP_NEAR = 15
WRONG_MANIFEST_DIFF = 0.25
DEEP_WARN_SHARE = 0.30
ONE_PRODUCT_SHARE = 0.40
AVERAGED_WARN_SHARE = 0.40
CASE_PIECES, CASE_RETAIL = 6, 60.0
SKIP_SHARE = 0.40
RATES_KEY = 'buying:lot-review:rates:v4'
RATES_SECONDS = 6 * 3600

_CATEGORIES = set(TAXONOMY_V1_CATEGORY_NAMES)
CATEGORY_SHORT = {
    'Kitchen & dining': 'Kitchen', 'Furniture': 'Furniture', 'Outdoor & patio furniture': 'Patio',
    'Home décor & lighting': 'Décor', 'Household & cleaning': 'Household', 'Bedding & bath': 'Bedding & bath',
    'Storage & organization': 'Storage', 'Toys & games': 'Toys', 'Sports & outdoors': 'Sports',
    'Tools & hardware': 'Tools', 'Office & school supplies': 'Office', 'Electronics': 'Electronics',
    'Baby & kids': 'Baby', 'Health, beauty & personal care': 'Beauty', 'Apparel & accessories': 'Apparel',
    'Books & media': 'Media', 'Pet supplies': 'Pets', 'Party, seasonal & novelty': 'Party & seasonal',
    MIXED: 'Mixed', 'Lawn & garden': 'Garden', 'Appliances': 'Appliances', 'Arts & crafts': 'Crafts', 'Automotive': 'Auto',
}
# Goods tied to a day: the months it still makes sense to buy them.
SEASONS = (
    ('Christmas', re.compile(
        r"\b(?:christmas|x-?mas|santa|reindeer|nutcracker|advent calendar|tree skirt|tree topper|stocking holder|"
        r"ornaments?|gingerbread|snowman|holiday (?:d[eé]cor|lights?|decorations?|collection))\b", re.I), range(7, 12)),
    ('Halloween', re.compile(r"\b(?:halloween|jack[- ]o'?[- ]lantern|trick or treat|haunted)\b", re.I), range(6, 10)),
    ('Easter', re.compile(r'\b(?:easter)\b', re.I), range(1, 4)),
    ("Valentine's", re.compile(r"\bvalentine'?s?\b", re.I), (12, 1)),
    ('Thanksgiving', re.compile(r'\b(?:thanksgiving)\b', re.I), range(8, 11)),
)
SEASON_WARN_SHARE, SEASON_PASS_SHARE = 0.25, 0.50
# Bill never buys these: a lot led by one, or a manifest with SKIP_SHARE of its retail in them.
SKIP_RE = re.compile(
    r'\b(?:area rugs?|rugs?|picture frames?|wall frames?|photo frames?|frames|flooring|floor tiles?|'
    r'laminate planks?|vinyl planks?)\b', re.I)
# "Bed frame" and "frame set" hardware are not picture frames.
NOT_SKIP_RE = re.compile(r'\bbed\s+frames?\b|\brug\s+(?:cleaner|doctor|shampoo)', re.I)
_CASE_RE = re.compile(r'(\d{1,3}) PC ')  # Walmart's own form, in capitals
_LEAD_RE = re.compile(r'^.*?\b(?:pallets?|pallet spaces?\)?|truckload(?:\s*\([^)]*\))?)\s+of\s+', re.I)


# ── Rates: what a sale brings in, as a share of retail ───────────────────────

_ITEM = '''
from inventory_item i
join inventory_purchaseorder po on po.id = i.purchase_order_id
join inventory_vendor v on v.id = po.vendor_id
left join inventory_product p on p.id = i.product_id
left join inventory_category c on c.id = p.category_id
left join inventory_productprofile f on f.product_id = i.product_id
left join pos_binitem b on b.item_id = i.id
'''
_CATEGORY = "coalesce(nullif(f.category, ''), c.name, '')"

_RATES_SQL = f'''
select v.code, {_CATEGORY}, count(*), sum(i.retail), sum(coalesce(i.sold_net, i.sold_for))
{_ITEM}
where i.sold_at >= %s and i.sold_for > 0 and i.retail > 0 and i.retail < 10000 and b.id is null
group by 1, 2
'''

# Sold at its price, against that plus the shelf and THE BINS (retail), of the pieces checked in long enough ago.
_MOVES_SQL = f'''
select v.code, {_CATEGORY}, count(*), sum(i.retail),
       coalesce(sum(i.retail) filter (where i.sold_at is not null and b.id is null), 0)
{_ITEM}
where i.checked_in_at >= %s and i.checked_in_at < %s and i.retail > 0 and i.retail < 10000
  and (i.sold_at is not null or i.status = 'on_shelf')
group by 1, 2
'''

# Units: sold in the last weeks, on the shelf now, THE BINS aside.
_UNITS_SQL = f'''
select {_CATEGORY}, count(*) filter (where i.sold_at >= %s), count(*) filter (where i.status = 'on_shelf')
{_ITEM}
where b.id is null and (i.sold_at >= %s or i.status = 'on_shelf')
group by 1
'''

# Our past trucks: seller, retail per unit, and the share of the value left when units 11+ of a product count at 30%.
_DEPTH_SQL = '''
with product as (
    select r.purchase_order_id as po, sum(r.quantity) as qty, sum(r.quantity * r.unit_retail) as ext
    from inventory_manifestrow r
    where r.unit_retail > 0 and r.quantity > 0
    group by 1, coalesce('p' || r.matched_product_id, 'u' || nullif(r.identifiers->>'upc', ''), 't' || lower(r.title))
)
select v.code, sum(p.ext) / sum(p.qty),
       sum(case when p.qty > %s then p.ext * (%s + %s * (p.qty - %s)) / p.qty else p.ext end) / sum(p.ext)
from product p
join inventory_purchaseorder o on o.id = p.po
join inventory_vendor v on v.id = o.vendor_id
group by p.po, v.code
having sum(p.ext) > 500
'''


@dataclass
class Shares:
    """A share (a / b) per seller x category; a thin cell leans on the category everywhere, scaled to the seller."""

    fallback: float
    cap: float
    cells: dict[tuple[str, str], tuple[float, int]] = field(default_factory=dict)
    sellers: dict[str, tuple[float, int]] = field(default_factory=dict)
    categories: dict[str, tuple[float, int]] = field(default_factory=dict)
    overall: float = 0.0

    @classmethod
    def build(cls, rows: Iterable[tuple], *, fallback: float, cap: float) -> Shares:
        """Rows of (seller, category, pieces, whole, part)."""
        cells: dict[Any, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])
        sellers: dict[Any, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])
        categories: dict[Any, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])
        everything = [0, 0.0, 0.0]
        for code, category, n, whole, part in rows:
            for agg in (cells[(code, category)], sellers[code], categories[category], everything):
                agg[0] += int(n)
                agg[1] += float(whole or 0)
                agg[2] += float(part or 0)

        def out(bucket):
            return {k: (v[2] / v[1], int(v[0])) for k, v in bucket.items() if v[1] > 0}

        enough = everything[0] >= MIN_RATE_SOLD and everything[2] > 0
        return cls(fallback, cap, out(cells), out(sellers), out(categories), everything[2] / everything[1] if enough else fallback)

    def get(self, code: str, category: str) -> tuple[float, str]:
        """(the share, where it comes from)."""
        base = self.overall or self.fallback
        seller = self.sellers.get(code)
        level = seller[0] if seller and seller[1] >= MIN_RATE_SOLD else base
        if category == MIXED:
            return min(self.cap, level), 'seller'
        everywhere = self.categories.get(category)
        lean, basis = level, 'seller'
        if everywhere and everywhere[1] >= MIN_RATE_SOLD:
            lean, basis = min(self.cap, everywhere[0] * level / base), 'category'
        cell = self.cells.get((code, category))
        if not cell:
            return lean, basis
        ratio, n = cell
        return min(self.cap, (ratio * n + lean * LEAN) / (n + LEAN)), 'seller category' if n >= MIN_RATE_SOLD else basis


@dataclass
class Rates:
    """What our own sales say: brought in / retail, sell-through, weekly units, and what depth left of past trucks."""

    sold: Shares = field(default_factory=lambda: Shares(FALLBACK_RATE, PRODUCT_RETAIL_CAP))
    moves: Shares = field(default_factory=lambda: Shares(FALLBACK_MOVES, 0.95))
    units: dict[str, tuple[float, int]] = field(default_factory=dict)  # category -> (sold a week, on the shelf)
    depth: list[tuple[str, float, float]] = field(default_factory=list)  # (seller, retail per unit, share kept)

    def rate(self, code: str, category: str) -> tuple[float, str]:
        return self.sold.get(code, category)

    def _trucks(self, code: str) -> list[tuple[str, float, float]]:
        trucks = [t for t in self.depth if t[0] == code]
        return trucks if len(trucks) >= 5 else self.depth

    def keep(self, code: str, per_unit: float | None) -> float:
        """The share of its value a lot like this keeps once deep products are cut: our past trucks nearest in retail per unit."""
        trucks = self._trucks(code)
        if not trucks:
            return 1.0
        if per_unit:
            trucks = sorted(trucks, key=lambda t: abs(math.log(t[1] / per_unit)))[:KEEP_NEAR]
        return sum(t[2] for t in trucks) / len(trucks)

    def per_unit(self, code: str) -> float | None:
        """This seller's usual retail per unit, for listings that do not say how many units."""
        values = sorted(t[1] for t in self._trucks(code))
        return values[len(values) // 2] if values else None

    def weeks_on_shelf(self, category: str) -> float | None:
        week, shelf = self.units.get(category, (0.0, 0))
        return shelf / week if week >= 1 else None


def load_rates(*, use_cache: bool = True) -> Rates:
    if use_cache:
        hit = cache.get(RATES_KEY)
        if hit is not None:
            return hit
    now = timezone.now()
    weeks_ago = now - timedelta(days=WEEKLY_DAYS)
    with connection.cursor() as cur:
        cur.execute(_RATES_SQL, [now - timedelta(days=RATE_DAYS)])
        sold = Shares.build(cur.fetchall(), fallback=FALLBACK_RATE, cap=PRODUCT_RETAIL_CAP)
        cur.execute(_MOVES_SQL, [now - timedelta(days=MOVES_DAYS[1]), now - timedelta(days=MOVES_DAYS[0])])
        moves = Shares.build(cur.fetchall(), fallback=FALLBACK_MOVES, cap=0.95)
        cur.execute(_UNITS_SQL, [weeks_ago, weeks_ago])
        units = {name: (int(n) / (WEEKLY_DAYS / 7), int(shelf)) for name, n, shelf in cur.fetchall()}
        cur.execute(_DEPTH_SQL, [KEEP_UNITS, KEEP_UNITS, BIN_SHARE, KEEP_UNITS])
        depth = [(code, float(unit), min(1.0, float(kept))) for code, unit, kept in cur.fetchall() if unit and unit > 0]
    rates = Rates(sold, moves, units, depth)
    cache.set(RATES_KEY, rates, RATES_SECONDS)
    return rates


def product_prices(product_ids: set[int]) -> dict[int, dict[str, Any]]:
    """Product id -> how many we sold, the share of retail they brought in (the last year when it has 2+), how many are out.
    THE BINS aside: a piece flushed at a tenth of retail says nothing about its price."""
    if not product_ids:
        return {}
    good = 'sold_at is not null and sold_for > 0 and retail > 0 and retail < 10000'
    with connection.cursor() as cur:
        cur.execute(
            f'''select product_id,
                       count(*) filter (where sold_at is not null and sold_for > 0),
                       avg(coalesce(sold_net, sold_for)) filter (where sold_at is not null and sold_for > 0),
                       count(*) filter (where status = 'on_shelf'),
                       count(*) filter (where {good}),
                       sum(coalesce(sold_net, sold_for)) filter (where {good}) / nullif(sum(retail) filter (where {good}), 0),
                       count(*) filter (where {good} and sold_at >= %s),
                       sum(coalesce(sold_net, sold_for)) filter (where {good} and sold_at >= %s)
                         / nullif(sum(retail) filter (where {good} and sold_at >= %s), 0)
                from inventory_item i where product_id = any(%s)
                  and not exists (select 1 from pos_binitem b where b.item_id = i.id) group by 1''',
            [*[timezone.now() - timedelta(days=PRODUCT_DAYS)] * 3, list(product_ids)],
        )
        out = {}
        for pid, sold, avg, shelf, n_all, all_time, n_year, year in cur.fetchall():
            ratio = year if n_year >= MIN_PRODUCT_SOLD else (all_time if n_all >= MIN_PRODUCT_SOLD else None)
            out[pid] = {
                'sold': int(sold), 'avg': float(avg or 0), 'shelf': int(shelf),
                'ratio': float(ratio) if ratio is not None else None,
            }
        return out


# ── Lines ────────────────────────────────────────────────────────────────────

def line_categories(rows: list[ManifestRow]) -> dict[int, str]:
    """Row number -> category, by Preprocessing's own rules; a line they cannot place takes its mapped category."""
    from apps.prep_steps.models import PrepLine
    from apps.prep_steps.services.load import _line_from_raw, find_columns
    from apps.prep_steps.services.rules import category_by_rule, product_categories

    headers: dict[str, None] = {}
    for row in rows[:50]:
        headers.update(dict.fromkeys(row.raw_data if isinstance(row.raw_data, dict) else {}))
    cols = find_columns(list(headers))
    known = product_categories({r.matched_product_id for r in rows if r.matched_product_id})
    out = {}
    for row in rows:
        raw = row.raw_data if isinstance(row.raw_data, dict) else {}
        x = PrepLine(raw=raw, **_line_from_raw(raw, cols))
        x.src_title = x.src_title or row.title or ''
        x.title, x.brand = x.src_title[:300], x.src_brand or row.brand or ''
        x.match_product_id = row.matched_product_id
        x.match_kind = ('like' if row.match_method == 'near' else 'is') if row.matched_product_id else ''
        name = category_by_rule(x, known)[0]
        if name not in _CATEGORIES or name == MIXED:
            name = (row.fast_cat_value or row.canonical_category or '').strip()
        out[row.row_number] = name if name in _CATEGORIES else MIXED
    return out


def _product_key(row: ManifestRow) -> str:
    """One product across split lines: the matched product, the UPC, else the title."""
    if row.matched_product_id:
        return f'p{row.matched_product_id}'
    upc = re.sub(r'\D', '', row.upc or '').lstrip('0')
    if len(upc) >= 8:
        return f'u{upc}'
    return 't' + ' '.join(sorted(re.findall(r'[a-z0-9]+', (row.title or '').lower())))


def season_of(text: str) -> str:
    return next((name for name, pattern, _ in SEASONS if pattern.search(text or '')), '')


def in_season(name: str, month: int | None = None) -> bool:
    month = month or timezone.localdate().month
    return next((month in months for season, _, months in SEASONS if season == name), True)


def is_skip_text(text: str) -> bool:
    return bool(SKIP_RE.search(NOT_SKIP_RE.sub(' ', text or '')))


def _tidy(price: float) -> float:
    """To the dollar, under $10 to the dime: no estimate knows more, and each x quantity adds up as shown."""
    return float(round(price)) if price >= 10 else round(price, 1)


def pieces_in(title: str, code: str, unit: float) -> int:
    """Pieces in one unit of this line. Walmart lists apparel and toys by the case, at the case's retail; a small number
    or a cheap one is a set sold as one ("6 PC Comb Hair Clip", $10.59)."""
    m = _CASE_RE.match(title or '') if code == 'WAL' and unit >= CASE_RETAIL else None
    return int(m.group(1)) if m and int(m.group(1)) >= CASE_PIECES else 1


def price_lines(rows: list[ManifestRow], code: str, rates: Rates, sales: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
    """Every manifest line with what it should sell for. Depth is counted per product across the manifest."""
    seen: dict[str, int] = defaultdict(int)
    categories = line_categories(rows)
    out = []
    for row in rows:
        qty = row.quantity if row.quantity and row.quantity > 0 else 1
        unit = float(row.retail_value) if row.retail_value and row.retail_value > 0 else 0.0
        category = categories[row.row_number]
        sale = sales.get(row.matched_product_id) if row.matched_product_id else None
        if sale and unit and sale['ratio'] is not None:
            each, basis = unit * min(sale['ratio'], PRODUCT_RETAIL_CAP), 'ours'
        elif sale and not unit and sale['sold'] >= MIN_PRODUCT_SOLD:
            each, basis = sale['avg'], 'ours'
        else:
            rate, basis = rates.rate(code, category)
            each = unit * rate
        each = _tidy(each)
        key = _product_key(row)
        pieces = pieces_in(row.title, code, unit)
        before = seen[key]
        seen[key] = before + qty * pieces
        to_bins = min(qty, max(0, before + qty * pieces - KEEP_UNITS) / pieces)
        to_bins = int(to_bins) if to_bins == int(to_bins) else round(to_bins, 2)  # part of a case
        total = each * (qty - to_bins) + each * BIN_SHARE * to_bins
        out.append({
            'row': row.row_number,
            'title': row.title or '',
            'brand': row.brand or '',
            'qty': qty,
            'retail': round(unit, 2),
            'ext': round(unit * qty, 2),
            'category': category,
            'sells': round(each, 2),
            'to_bins': to_bins,
            'total': round(total, 2),
            'basis': basis,
            'sold': sale['sold'] if sale else 0,
            'shelf': sale['shelf'] if sale else 0,
            'key': key,
        })
    return out


def summarize(lines: list[dict[str, Any]], listing_retail: float | None) -> dict[str, Any]:
    """The lot's totals, what is in it, its deep products and what to watch for."""
    retail = sum(x['ext'] for x in lines)
    sells = sum(x['total'] for x in lines)
    units = sum(x['qty'] for x in lines)
    cats: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0, 0, 0.0, 0])
    seasons: dict[str, float] = defaultdict(float)
    products: dict[str, dict[str, Any]] = {}
    for x in lines:
        for i, value in enumerate((x['ext'], x['total'], x['qty'], x['sells'] * BIN_SHARE * x['to_bins'], x['to_bins'])):
            cats[x['category']][i] += value
        season = season_of(x['title'])
        if season:
            seasons[season] += x['ext']
        p = products.setdefault(x['key'], {'title': x['title'], 'qty': 0, 'ext': 0.0, 'to_bins': 0})
        p['qty'] += x['qty']
        p['ext'] += x['ext']
        p['to_bins'] += x['to_bins']
    deep = sorted((p for p in products.values() if p['to_bins'] > 0), key=lambda p: -p['ext'])
    base = retail or 1.0
    deep_share = sum(p['ext'] for p in deep) / base
    top = max(products.values(), key=lambda p: p['ext'], default=None)
    ours = sum(x['ext'] for x in lines if x['basis'] == 'ours') / base
    averaged = sum(x['total'] for x in lines if x['basis'] == 'seller') / (sells or 1.0)
    skip_share = sum(x['ext'] for x in lines if is_skip_text(x['title'])) / base
    wrong = bool(listing_retail and retail and abs(retail - listing_retail) / listing_retail > WRONG_MANIFEST_DIFF)
    return {
        'retail': round(retail, 2),
        'sells_for': round(sells, 2),
        'units': units,
        'lines': len(lines),
        'products': len(products),
        'categories': [
            {
                'name': name, 'share': round(v[0] / base, 4), 'sells': round(v[1], 2), 'units': v[2],
                'deep': round(v[3], 2), 'to_bins': v[4],  # of ``sells`` and ``units``: past 10 of one product
            }
            for name, v in sorted(cats.items(), key=lambda kv: -kv[1][0])
        ],
        'deep': [{'title': p['title'][:120], 'qty': p['qty'], 'ext': round(p['ext'], 2), 'to_bins': p['to_bins']} for p in deep[:12]],
        'deep_share': round(deep_share, 4),
        'top_share': round((top['ext'] / base) if top else 0, 4),
        'top_title': (top['title'][:120] if top else ''),
        'ours_share': round(ours, 4),
        'averaged_share': round(averaged, 4),  # of the value: neither the item nor its category said what it sells for
        'skip_share': round(skip_share, 4),
        'seasons': {name: round(v / base, 4) for name, v in seasons.items() if v / base >= 0.05},
        'zero_lines': sum(1 for x in lines if x['total'] <= 0),
        'wrong_manifest': wrong,
    }


# ── No manifest: rough ───────────────────────────────────────────────────────

_UNITS_RE = re.compile(r',?\s*(\d[\d,]*)\s+(?:Units|Pairs|Items|Pieces|Pcs)\b', re.I)


def units_from_title(title: str) -> int | None:
    m = _UNITS_RE.search(title or '')
    return int(m.group(1).replace(',', '')) if m else None


def title_mix(auction: Auction) -> dict[str, float]:
    """The title's category mix (the sweep's estimate, shares of 1); Mixed when there is none."""
    raw = auction.ai_category_estimates if isinstance(auction.ai_category_estimates, dict) else {}
    mix = {}
    for name, v in raw.items():
        try:
            share = float(v)
        except (TypeError, ValueError):
            continue
        if name in _CATEGORIES and share > 0:
            mix[name] = share
    total = sum(mix.values())
    return {k: v / total for k, v in mix.items()} if total > 0 else {MIXED: 1.0}


def rough(auction: Auction, rates: Rates) -> dict[str, Any]:
    """No manifest: retail x the title's mix at our rates x what depth leaves. Good for sorting, never a bid number."""
    retail = float(auction.total_retail_value or 0)
    code = SELLER_TERMS.get(auction.marketplace.slug, DEFAULT_TERMS)[0]
    units = units_from_title(auction.title)
    keep = rates.keep(code, retail / units if units and retail else None)
    per_unit = None if units else rates.per_unit(code)
    count = units or (retail / per_unit if per_unit else 0)
    deep = (1 - keep) / (1 - BIN_SHARE)  # the share of the value past 10 units of a product that leaves ``keep``
    cats = []
    for name, share in sorted(title_mix(auction).items(), key=lambda kv: -kv[1]):
        full = retail * share * rates.rate(code, name)[0]
        cats.append({
            'name': name, 'share': round(share, 4), 'units': round(count * share), 'sells': round(full * keep, 2),
            'deep': round(full * deep * BIN_SHARE, 2), 'to_bins': round(count * share * deep),
        })
    return {
        'retail': round(retail, 2),
        'sells_for': round(sum(c['sells'] for c in cats), 2) if retail else None,
        'categories': cats,
    }


def brings_in(slug: str, categories: list[dict[str, Any]], rates: Rates) -> dict[str, Any] | None:
    """
    What the lot should really bring in: per category, the share that sells at its price (our sell-through, less when
    the lot is more than ``ROOM_WEEKS`` weeks of our sales) and the rest at ``BIN_SHARE`` in THE BINS. Units past 10 of
    one product are in THE BINS from the start (``deep``, their value there): not cut again, and not in the way of the rest.
    ``at_price`` = the dollars sold at their price; ``moves`` = their share of every unit at its price.
    """
    code = SELLER_TERMS.get(slug, DEFAULT_TERMS)[0]
    total = at_price = full = 0.0
    weeks, weeks_in = 0.0, ''
    for c in categories:
        deep, units = c.get('deep') or 0.0, c.get('units') or 0
        week = max(rates.units.get(c['name'], (0.0, 0))[0], 1.0)  # a category we hardly sell counts as one unit a week
        shelf = c['name'] != MIXED and bool(rates.units)  # Mixed is not a shelf of its own
        lasts = units / week if shelf else 0.0
        room = (units - (c.get('to_bins') or 0)) / week if shelf else 0.0
        share = rates.moves.get(code, c['name'])[0] * min(1.0, ROOM_WEEKS / room if room > 0 else 1.0)
        first = c['sells'] - deep
        at_price += first * share
        total += first * (share + (1 - share) * BIN_SHARE) + deep
        full += first + deep / BIN_SHARE
        if lasts > weeks and c['share'] >= 0.1:
            weeks, weeks_in = lasts, c['name']
    if total <= 0:
        return None
    return {
        'total': round(total, 2), 'at_price': round(at_price, 2), 'moves': round(at_price / full, 3),
        'weeks': round(weeks, 1), 'weeks_in': weeks_in,
    }


# ── Money and verdict (from the price and freight now) ───────────────────────

def landed_cost(slug: str, bid: float, freight: float | None) -> float:
    _, fee, card = SELLER_TERMS.get(slug, DEFAULT_TERMS)
    return (bid * (1 + fee) + (freight or 0.0)) * (1 + card)


def money(slug: str, sells_for: float | None, freight: float | None, price: float | None) -> dict[str, Any]:
    _, fee, card = SELLER_TERMS.get(slug, DEFAULT_TERMS)

    def cap(share: float) -> int | None:
        if sells_for is None or freight is None:
            return None
        bid = (sells_for * share / (1 + card) - freight) / (1 + fee)
        return max(0, math.floor(bid / 10) * 10)

    return {
        'fee_rate': fee,
        'card_rate': card,
        'landed': round(landed_cost(slug, price, freight), 2) if price is not None else None,
        'max': cap(MAX_SHARE),
        'stretch': cap(STRETCH_SHARE),
        'landed_at_max': round(sells_for * MAX_SHARE, 2) if sells_for is not None else None,
        'landed_at_stretch': round(sells_for * STRETCH_SHARE, 2) if sells_for is not None else None,
    }


BID, STRETCH, CHECK, OVER, PASS, NO_MATH = 'bid', 'stretch', 'check', 'over', 'pass', 'no_math'


def lead_words(title: str) -> str:
    """The lot's first-named goods: "4 Pallets of Rugs & Tabletop Items, 158 Units" -> "Rugs"."""
    body = _LEAD_RE.sub('', title or '')
    return re.split(r',|&|/|\band\b', body, maxsplit=1)[0].strip()


def off_season(auction: Auction, summary: dict[str, Any] | None) -> tuple[str, float]:
    """(the holiday the lot missed, its share of the retail): named first in the title = all of it."""
    if summary is None:
        name = season_of(lead_words(auction.title))
        return (name, 1.0) if name and not in_season(name) else ('', 0.0)
    missed = {n: v for n, v in (summary.get('seasons') or {}).items() if v >= SEASON_WARN_SHARE and not in_season(n)}
    name = max(missed, key=missed.get, default='')
    return name, missed.get(name, 0.0)


def verdict(auction: Auction, summary: dict[str, Any] | None, m: dict[str, Any], price: float | None) -> tuple[str, list[dict[str, str]]]:
    """What to do with the lot, and its flags: a tag for the list, a line for the window. ``summary`` is None without a manifest."""
    flags: list[dict[str, str]] = []

    def flag(tag: str, text: str, tone: str = 'warn') -> None:
        flags.append({'tag': tag, 'text': text, 'tone': tone})

    if 'salvage' in (auction.condition_summary or '').lower():
        flag('Salvage', 'B-Stock sells it as salvage; Dash prices goods that work', 'bad')
        return PASS, flags
    season, share = off_season(auction, summary)
    if season:
        flag(f'{season} over', f'{share:.0%} {season} goods, and {season} is over', 'bad' if share >= SEASON_PASS_SHARE else 'warn')
        if share >= SEASON_PASS_SHARE:
            return PASS, flags
    if summary is None:
        if is_skip_text(lead_words(auction.title)):
            flag('Rugs, frames, floors', 'Led by rugs, frames or flooring', 'bad')
            return PASS, flags
    else:
        if summary.get('wrong_manifest'):
            flag('Wrong manifest?', f"Manifest retail ${summary['retail']:,.0f} is far off the listing", 'bad')
        if summary['skip_share'] >= SKIP_SHARE:
            flag('Rugs, frames, floors', f"{summary['skip_share']:.0%} rugs, frames or flooring", 'bad')
            return PASS, flags
        if summary['top_share'] >= ONE_PRODUCT_SHARE:
            flag('One product', f"One product is {summary['top_share']:.0%} of it: {summary['top_title']}", 'bad')
            return PASS, flags
        if summary['deep_share'] >= DEEP_WARN_SHARE:
            flag(f"Deep {summary['deep_share']:.0%}", f"{summary['deep_share']:.0%} of retail is in products over {KEEP_UNITS} units")
        if summary['averaged_share'] >= AVERAGED_WARN_SHARE:
            flag(f"Averaged {summary['averaged_share']:.0%}", f"{summary['averaged_share']:.0%} of the value is priced at the seller's average")
    if m['max'] is None:
        if summary is None and not auction.total_retail_value:
            flag('No retail', 'B-Stock shows no retail')
        else:
            flag('No freight', 'No freight quote or city yet')
        return NO_MATH, flags
    if m['stretch'] <= 0:
        flag('Freight', 'Freight costs more than the lot can carry', 'bad')
        return PASS, flags
    if summary is not None and summary.get('wrong_manifest'):
        return NO_MATH, flags
    if price is not None and price > m['stretch']:
        return OVER, flags
    if summary is None:
        return CHECK, flags
    return (BID if m['max'] > 0 and (price is None or price <= m['max']) else STRETCH), flags


# ── Store ────────────────────────────────────────────────────────────────────

_NOT_PRICED = {'key': '', 'sells_for': None, 'summary': {}, 'lines': [], 'reviewed_at': None}
# A stored line, in this order (a list, not a dict: a big truck has 5,000 lines).
LINE_COLS = ('title', 'brand', 'qty', 'retail', 'category', 'sells', 'to_bins', 'total', 'basis', 'sold', 'shelf')
KEEP_CLOSES, KEEP_LINES = timedelta(days=7), timedelta(days=14)


def manifest_key(auction: Auction) -> str:
    from apps.buying.services.manifest_analysis import freshness_key

    return freshness_key(auction)


def lot_lines(auction: Auction, rates: Rates | None = None) -> list[dict[str, Any]]:
    rows = list(ManifestRow.objects.filter(auction=auction).order_by('row_number'))
    code = SELLER_TERMS.get(auction.marketplace.slug, DEFAULT_TERMS)[0]
    sales = product_prices({r.matched_product_id for r in rows if r.matched_product_id})
    return price_lines(rows, code, rates or load_rates(), sales)


def _unprice(auction: Auction) -> None:
    LotReview.objects.filter(auction=auction).exclude(key='').update(**_NOT_PRICED)


def review_lot(auction: Auction, *, rates: Rates | None = None) -> LotReview | None:
    """Price the lot's manifest and store it; with no manifest an old pricing is removed. Seconds to a minute: jobs only."""
    from apps.buying.services.manifest_analysis import analyze_if_stale

    if not ManifestRow.objects.filter(auction=auction).exists():
        _unprice(auction)
        return None
    analyze_if_stale(auction)  # matches the lines to our products
    key, at = manifest_key(auction), timezone.now()  # from before the lines are read: a newer manifest shows as newer
    lines = lot_lines(auction, rates)
    listing = float(auction.total_retail_value) if auction.total_retail_value else None
    summary = summarize(lines, listing)
    lines.sort(key=lambda x: -x['total'])
    review, _ = LotReview.objects.update_or_create(
        auction=auction,
        defaults={
            'key': key,
            'sells_for': Decimal(str(summary['sells_for'])),
            'summary': summary,
            'lines': [[x[c] for c in LINE_COLS] for x in lines],
            'reviewed_at': at,
        },
    )
    return review


def is_current(auction: Auction, review: LotReview | None) -> bool:
    """The stored numbers are for the manifest the lot has now, from its time alone (no query): an old max never shows
    beside a new manifest while its lines are being priced."""
    return bool(
        review is not None and review.key and review.reviewed_at
        and (auction.manifest_pulled_at is None or review.reviewed_at >= auction.manifest_pulled_at)
    )


def is_priced(auction: Auction) -> bool:
    """The stored pricing is for the manifest the lot has now."""
    key = manifest_key(auction)
    return not key.startswith('0:') and LotReview.objects.filter(auction=auction, key=key).exists()


def review_if_stale(auction: Auction) -> bool:
    """Price again when the manifest changed (or went away) since the last time."""
    have = LotReview.objects.filter(auction=auction).values_list('key', flat=True).first() or ''
    key = manifest_key(auction)
    if key.startswith('0:'):
        if have:
            _unprice(auction)
        return bool(have)
    if have == key:
        return False
    review_lot(auction)
    return True


def prune() -> int:
    """Lots long over: drop what only the live page needed, and the lines of priced ones he did not buy (totals stay for the report cards)."""
    now = timezone.now()
    gone, _ = LotReview.objects.filter(key='', auction__end_time__lt=now - KEEP_CLOSES).delete()
    over = LotReview.objects.filter(auction__end_time__lt=now - KEEP_LINES, auction__purchase_order__isnull=True)
    over.exclude(lines=[], closes=[]).update(lines=[], closes=[], close_ids=[])
    return gone


def review_live(*, force: bool = False) -> dict[str, int]:
    """Every live lot: its similar closes, and its manifest priced when it is new, changed, or a day old."""
    from apps.buying.services import likely_close
    from apps.buying.services.live_lots import live_queryset

    prune()
    lots = list(live_queryset().annotate(n_rows=Count('manifest_rows')))
    closes = likely_close.refresh([a for a in lots if a.total_retail_value], force=force)
    lots = [a for a in lots if a.n_rows]
    have = {
        pk: (key, at)
        for pk, key, at in LotReview.objects.filter(auction_id__in=[a.pk for a in lots]).values_list('auction_id', 'key', 'reviewed_at')
    }
    old = timezone.now() - timedelta(days=1)
    rates = None
    done = failed = 0
    for a in lots:
        key, at = have.get(a.pk, ('', None))
        try:
            if not force and at is not None and at > old and key == manifest_key(a):
                continue
            rates = rates or load_rates()
            review_lot(a, rates=rates)
            done += 1
        except Exception:  # noqa: BLE001 - one bad manifest never stops the round
            logger.exception('lot review failed for auction %s', a.pk)
            failed += 1
    return {'with_manifest': len(lots), 'reviewed': done, 'failed': failed, 'closes': closes}


# ── Off the request ──────────────────────────────────────────────────────────

def _busy_key(auction_id: int) -> str:
    return f'buying:lot-review:busy:{auction_id}'


def is_pricing(auction_id: int) -> bool:
    return cache.get(_busy_key(auction_id)) is not None


def price_soon(auction_ids: list[int]) -> list[int]:
    """Sort the new manifests' lines into categories (AI for words we have not seen) and price them in a thread. Returns the ones started."""
    mine = [pk for pk in dict.fromkeys(auction_ids) if cache.add(_busy_key(pk), 1, 900)]
    if mine:
        transaction.on_commit(lambda: threading.Thread(target=_price_thread, args=(mine,), name=f'price-lots-{mine[0]}', daemon=True).start())
    return mine


def _price_thread(auction_ids: list[int]) -> None:
    from apps.buying.services.live_lots import clear_cache
    from apps.buying.services.manifest_pull import map_categories_and_value

    close_old_connections()
    try:
        for pk in auction_ids:
            try:
                auction = Auction.objects.select_related('marketplace').get(pk=pk)
                map_categories_and_value(auction)  # ends in recompute_auction_full, which prices the lot
                review_if_stale(auction)
            except Exception:  # noqa: BLE001 - the next lot still gets priced; the hourly job tries this one again
                logger.exception('pricing auction %s failed', pk)
            finally:
                cache.delete(_busy_key(pk))
                clear_cache()
    finally:
        connections.close_all()
