"""What a live lot will likely close at, and the chance our max wins it (Auctions redo, 2026-12-24).

Two sources, blended:

1. **Similar lots.** The ``NEIGHBORS`` closed lots of the last ``TRAIN_DAYS`` days most like this one from the same
   seller (category mix, condition, retail, pallets, how long ago), each as closing price / retail. Kept on the lot
   (``LotReview.closes``) by the hourly job, so a page read is only arithmetic. Closes below the price now are cut.
2. **The price now.** In the last day a lot's own price says more and more: ``GROWTH`` is what the price 6 hours and
   1 hour out grew to by the close (in between on a log scale).

Checked 2026-12-24 on lots it had not seen. Similar lots alone (2,500 closes of the last 30 days): a middle guess misses
by about 1.4x either way, which is why the page shows a range. With the price now blended in (the held-out half of
2,486 saved prices): a 60-80% chance won 68% of the time a day out, 82% six hours out, 83% one hour out; an 80-100%
chance won 97% to 99%, so the page never says more than ``WIN_CAP``.

Register: ``buying_auction`` (current_price at the last look, end_time, last_updated_at, total_retail_value,
ai_category_estimates, condition_summary, pallet_count, bid_count, buy_now_price, last_listed_at). Flags: a close is the
last price we saw, up to 75 minutes before the end, times 1.06 when it had bids (the median last-minutes rise, 322
lots). Left out: lots with a Buy Now price and no bids (that price is no bid), retail under $300, a price over 80% of
retail. Sellers that need a login (Costco) have few closes seen that late, so they often have no answer: fewer than
``MIN_CLOSES`` = no win chance shown.
"""
from __future__ import annotations

import heapq
import math
from datetime import timedelta
from typing import Any

from django.db.models import F, Q
from django.utils import timezone

from apps.buying.models import Auction, LotReview

NEIGHBORS = 30
MIN_CLOSES = 25
TRAIN_DAYS = 150
SEEN_WITHIN = timedelta(minutes=75)
LATE_RISE = 1.06
MIN_RETAIL = 300
MAX_RATIO = 0.8
WIN_CAP = 0.97
REFRESH_AFTER = timedelta(hours=24)
# How much each difference counts when picking similar lots.
W_MIX, W_CONDITION, W_RETAIL, W_PALLETS, W_AGE = 2.0, 1.0, 1.0, 0.4, 2.0

# Price at the close / price then, for lots with bids: the 10th to 90th percentile.
GROWTH = {
    1: (1.06, 1.06, 1.08, 1.19, 1.32, 1.52, 1.75, 2.11, 3.01),
    6: (1.06, 1.12, 1.34, 1.59, 1.89, 2.25, 2.78, 3.63, 6.50),
}
# (hours left, weight on the price now); in between on a log scale.
GROWTH_WEIGHT = ((1.0, 0.55), (6.0, 0.35), (24.0, 0.0))


def condition_of(text: str) -> str:
    s = (text or '').lower()
    if 'salvage' in s or 'scratch' in s:
        return 'damaged'
    if 'like new' in s:
        return 'like new'
    if 'new' in s:
        return 'new'
    if 'fair' in s:
        return 'fair'
    return 'good'


def _mix(raw: Any) -> dict[str, float]:
    """The category mix as a unit vector."""
    out: dict[str, float] = {}
    for name, v in (raw.items() if isinstance(raw, dict) else ()):
        try:
            share = float(v)
        except (TypeError, ValueError):
            continue
        if share > 0:
            out[name] = share
    size = math.sqrt(sum(v * v for v in out.values()))
    return {k: v / size for k, v in out.items()} if size else {}


def _closed(marketplace_id: int, now) -> list[tuple]:
    """The seller's usable closed lots: (mix, condition, log retail, log pallets, end time, close / retail, id)."""
    rows = Auction.objects.filter(
        Q(buy_now_price__isnull=True) | Q(bid_count__gt=0),  # with bids, its Buy Now window passed without a sale
        marketplace_id=marketplace_id,
        end_time__lt=now,
        end_time__gte=now - timedelta(days=TRAIN_DAYS),
        total_retail_value__gte=MIN_RETAIL,
        current_price__gt=0,
        last_updated_at__gte=F('end_time') - SEEN_WITHIN,
    ).exclude(listing_type=Auction.LISTING_TYPE_CONTRACT).exclude(
        last_listed_at__lt=F('end_time') - SEEN_WITHIN,  # the price is as old as the last look at the seller's list
    ).values_list(
        'ai_category_estimates', 'condition_summary', 'total_retail_value', 'pallet_count', 'end_time', 'current_price', 'bid_count', 'pk',
    )
    out = []
    for mix, condition, retail, pallets, end, price, bids, pk in rows.iterator(chunk_size=2000):
        ratio = float(price) / float(retail)
        if ratio > MAX_RATIO:
            continue
        out.append((
            _mix(mix), condition_of(condition), math.log(float(retail)), math.log(pallets or 1), end,
            ratio * (LATE_RISE if bids else 1.0), pk,
        ))
    return out


def similar_lots(a: Auction, closed: list[tuple], now=None) -> list[tuple[float, int]]:
    """(close / retail, id) of the most similar lots, low to high; [] when there are too few to say."""
    retail = float(a.total_retail_value or 0)
    if retail <= 0 or len(closed) < MIN_CLOSES:
        return []
    now = now or timezone.now()
    mix, condition = _mix(a.ai_category_estimates), condition_of(a.condition_summary)
    log_retail, log_pallets = math.log(max(retail, 1.0)), math.log(a.pallet_count or 1)

    def distance(row: tuple) -> float:
        same = sum(v * row[0].get(k, 0.0) for k, v in mix.items())
        return (
            W_MIX * (1 - same)
            + (0.0 if row[1] == condition else W_CONDITION)
            + W_RETAIL * abs(log_retail - row[2])
            + W_PALLETS * abs(log_pallets - row[3])
            + W_AGE * (now - row[4]).total_seconds() / 86400 / 90
        )

    near = heapq.nsmallest(NEIGHBORS, closed, key=distance)
    return sorted((round(row[5], 5), row[6]) for row in near)


def refresh(lots: list[Auction], *, force: bool = False) -> int:
    """Find the similar closes of every live lot that has none yet or whose are a day old. Returns how many."""
    now = timezone.now()
    have = dict(LotReview.objects.filter(auction_id__in=[a.pk for a in lots]).values_list('auction_id', 'closes_at'))
    todo: dict[int, list[Auction]] = {}
    for a in lots:
        at = have.get(a.pk)
        if force or at is None or at < now - REFRESH_AFTER:
            todo.setdefault(a.marketplace_id, []).append(a)
    done = 0
    for marketplace_id, group in todo.items():
        closed = _closed(marketplace_id, now)
        for a in group:
            near = similar_lots(a, closed, now)
            LotReview.objects.update_or_create(
                auction=a, defaults={'closes': [share for share, _ in near], 'close_ids': [pk for _, pk in near], 'closes_at': now},
            )
            done += 1
    return done


def growth_weight(hours_left: float) -> float:
    if hours_left <= GROWTH_WEIGHT[0][0]:
        return GROWTH_WEIGHT[0][1]
    for (h0, w0), (h1, w1) in zip(GROWTH_WEIGHT, GROWTH_WEIGHT[1:]):
        if hours_left <= h1:
            t = math.log(hours_left / h0) / math.log(h1 / h0)
            return w0 + t * (w1 - w0)
    return 0.0


def points(
    closes: list[float], *, retail: float | None, price: float | None, bids: int, hours_left: float,
) -> list[tuple[float, float]]:
    """Every likely close in dollars with its weight (they add up to 1), low to high; [] = not enough to say."""
    if not retail or len(closes) < MIN_CLOSES:
        return []
    now = price or 0.0
    similar = [c * retail for c in closes]
    if now:
        similar = [c for c in similar if c >= now]
    weight = growth_weight(hours_left) if bids and now else 0.0
    if len(similar) < 3:
        # Bidding already passed what lots like this close at: only its own price is left to go on.
        if not (bids and now):
            return []
        similar, weight = [], 1.0
    out = [(c, (1 - weight) / len(similar)) for c in similar]
    if weight:
        t = min(1.0, math.log(max(hours_left, 1.0)) / math.log(6.0))  # from the 1 hour table to the 6 hour one
        growth = [near + t * (far - near) for near, far in zip(GROWTH[1], GROWTH[6])]
        out += [(now * g, weight / len(growth)) for g in growth]
    return sorted(out)


def outlook(odds: list[tuple[float, float]], *, price: float | None, max_bid: float | None) -> dict[str, Any] | None:
    """{low, mid, high, win}: the likely close in dollars and the chance ``max_bid`` wins. None = not enough to say."""
    if not odds:
        return None
    now = price or 0.0

    def at(share: float) -> float:
        run = 0.0
        for value, w in odds:
            run += w
            if run >= share - 1e-9:
                return value
        return odds[-1][0]

    win = None
    if max_bid is not None:
        win = 0.0 if max_bid < now or max_bid <= 0 else min(WIN_CAP, sum(w for value, w in odds if value <= max_bid))
    return {
        'low': round(at(0.25), 2), 'mid': round(at(0.5), 2), 'high': round(at(0.75), 2),
        'win': None if win is None else round(win, 3),
    }
