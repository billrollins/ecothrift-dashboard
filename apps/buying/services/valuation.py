"""Auction valuation recompute: CategoryStats-based need/rates, full vs lightweight paths."""

from __future__ import annotations

import logging
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db.models import F, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.buying.models import Auction, CategoryStats, ManifestRow
from apps.buying.services.condition import get_condition_shrink, shrink_for
from apps.buying.services.manifest_analysis import analyze_if_stale
from apps.buying.services.recovery import recovery_rate
from apps.buying.services.seller_factor import seller_factor
from apps.buying.services.price_target import (
    expected_close,
    get_revenue_calibration,
    handling_costs,
    price_target,
)
from apps.buying.services.shipping_formula import (
    estimate_for_auction,
    formula_amount,
    get_shipping_formula,
    is_truckload,
    load_origin_miles,
)
from apps.buying.taxonomy_v1 import MIXED_LOTS_UNCATEGORIZED
from apps.core.models import AppSetting

logger = logging.getLogger(__name__)


def get_global_shrinkage(using: str = 'default') -> Decimal:
    try:
        s = AppSetting.objects.using(using).get(key='pricing_shrinkage_factor')
        return Decimal(str(s.value))
    except AppSetting.DoesNotExist:
        return Decimal('0.15')
    except Exception:
        return Decimal('0.15')


def load_category_stats_dict(using: str = 'default') -> dict[str, CategoryStats]:
    return {c.category: c for c in CategoryStats.objects.using(using).all()}


def normalize_mix_at_write_time(raw: dict[str, Any] | None) -> dict[str, Decimal]:
    """Normalize category mix to weights summing to 1 (manifest % or fractional)."""
    if not raw:
        return {}
    vals: dict[str, Decimal] = {}
    for k, v in raw.items():
        if v is None:
            continue
        try:
            vals[str(k)] = Decimal(str(v))
        except Exception:
            continue
    if not vals:
        return {}
    pos = {k: abs(v) for k, v in vals.items()}
    s = sum(pos.values())
    if s == 0:
        return {}
    maxv = max(pos.values())
    if maxv > Decimal('1.5'):
        pos = {k: v / Decimal('100') for k, v in pos.items()}
        s = sum(pos.values())
    if s <= 0:
        return {}
    return {k: (v / s).quantize(Decimal('0.000001')) for k, v in pos.items()}


def _mix_for_auction(auction: Auction) -> dict[str, Decimal]:
    """Manifest mix first (retail-weighted on save); blend Mixed lots with AI when mapping is partial."""
    manifest = normalize_mix_at_write_time(dict(auction.manifest_category_distribution or {}))
    ai = normalize_mix_at_write_time(dict(auction.ai_category_estimates or {}))
    if manifest:
        mixed_w = manifest.get(MIXED_LOTS_UNCATEGORIZED, Decimal('0'))
        if mixed_w > Decimal('0') and ai:
            known = {k: v for k, v in manifest.items() if k != MIXED_LOTS_UNCATEGORIZED}
            blended: dict[str, Decimal] = dict(known)
            for k, w in ai.items():
                blended[k] = blended.get(k, Decimal('0')) + w * mixed_w
            return normalize_mix_at_write_time({k: float(v) for k, v in blended.items()})
        return manifest
    return ai


def _round_pct_to_100(raw_pct: dict[str, float]) -> dict[str, float]:
    rounded = {k: round(v, 2) for k, v in raw_pct.items()}
    gap = round(100.0 - sum(rounded.values()), 2)
    if abs(gap) >= 0.01 and rounded:
        biggest = max(rounded.keys(), key=lambda x: rounded[x])
        rounded[biggest] = round(rounded[biggest] + gap, 2)
    return rounded


def compute_and_save_manifest_distribution(auction: Auction) -> dict[str, float]:
    """Retail share per fast_cat_value, qty-weighted: SUM(qty * retail_value); null/blank -> Mixed lots.

    `ManifestRow.retail_value` is canonically per-unit MSRP, so extended retail per row is
    ``Coalesce(quantity, 1) * retail_value``. Percentages sum to 100. If total positive
    extended retail is zero (all null/zero), falls back to row-count weights.
    """
    sums: dict[str, Decimal] = defaultdict(lambda: Decimal('0'))
    counts: dict[str, int] = defaultdict(int)
    for r in ManifestRow.objects.filter(auction=auction).only(
        'fast_cat_value', 'retail_value', 'quantity'
    ):
        cat = (r.fast_cat_value or '').strip()
        if not cat:
            cat = MIXED_LOTS_UNCATEGORIZED
        counts[cat] += 1
        rv = r.retail_value
        if rv is not None and rv > 0:
            qty = r.quantity if r.quantity and r.quantity > 0 else 1
            sums[cat] += rv * Decimal(qty)

    total_retail = sum(sums.values())
    if total_retail > 0:
        tr = float(total_retail)
        raw_pct = {k: float(100.0 * float(v) / tr) for k, v in sums.items()}
    else:
        total = sum(counts.values())
        if total == 0:
            auction.manifest_category_distribution = None
            auction.save(update_fields=['manifest_category_distribution'])
            return {}
        raw_pct = {k: 100.0 * v / total for k, v in counts.items()}

    rounded = _round_pct_to_100(raw_pct)
    auction.manifest_category_distribution = {k: float(rounded[k]) for k in sorted(rounded.keys())}
    auction.save(update_fields=['manifest_category_distribution'])
    return dict(auction.manifest_category_distribution)


def get_valuation_source(auction: Auction) -> str:
    m = auction.manifest_category_distribution
    if isinstance(m, dict) and len(m) > 0:
        return 'manifest'
    a = auction.ai_category_estimates
    if isinstance(a, dict) and len(a) > 0:
        return 'ai'
    return 'none'


def _manifest_retail_sum(auction: Auction) -> Decimal:
    """Qty-weighted manifest retail (extended): SUM(Coalesce(quantity, 1) * retail_value).

    `ManifestRow.retail_value` is canonically per-unit MSRP.
    """
    agg = ManifestRow.objects.filter(auction=auction).aggregate(
        s=Sum(Coalesce(F('quantity'), Value(1)) * F('retail_value'))
    )
    s = agg.get('s')
    return s if s is not None else Decimal('0')


def _recovery_rate_for_category(stats: dict[str, CategoryStats], cat: str) -> Decimal:
    # The category's own rate, else the store-wide one: the categories added in 2026-09 have no
    # sales yet, and a rate of 0 valued their lots at $0 (R-055).
    return recovery_rate(stats, cat)


def _need_score_1to99_for_category(stats: dict[str, CategoryStats], cat: str) -> int:
    row = stats.get(cat)
    if row is not None:
        v = getattr(row, 'need_score_1to99', None)
        if v is not None:
            return int(v)
    m = stats.get(MIXED_LOTS_UNCATEGORIZED)
    if m is not None:
        v = getattr(m, 'need_score_1to99', None)
        if v is not None:
            return int(v)
    return 50


def _auction_need_from_mix(
    weights: dict[str, Decimal],
    stats: dict[str, CategoryStats],
) -> int:
    """Weighted SUMPRODUCT of per-category need_score_1to99, clamped 1-99."""
    if not weights:
        return 50
    total = Decimal('0')
    for cat, w in weights.items():
        total += w * Decimal(_need_score_1to99_for_category(stats, str(cat)))
    r = int(total.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    return max(1, min(99, r))


def infer_auction_completed_from_end_time(auction: Auction) -> bool:
    """If end_time is in the past, set status to closed (open/closing only)."""
    et = auction.end_time
    if et is None:
        return False
    now = timezone.now()
    if timezone.is_naive(et):
        et = timezone.make_aware(et, timezone.get_current_timezone())
    if et > now:
        return False
    if auction.status not in (Auction.STATUS_OPEN, Auction.STATUS_CLOSING):
        return False
    auction.status = Auction.STATUS_CLOSED
    auction.save(update_fields=['status'])
    return True


DEFAULT_SHIPPING_PER_PALLET = Decimal('100')
CENT = Decimal('0.01')


def get_shipping_per_pallet(using: str = 'default') -> Decimal:
    """Admin -> Assumptions ``buying_shipping_per_pallet``: $ per pallet when a city has no quotes."""
    try:
        v = Decimal(str(AppSetting.objects.using(using).get(key='buying_shipping_per_pallet').value))
        return v if v >= 0 else DEFAULT_SHIPPING_PER_PALLET
    except Exception:
        return DEFAULT_SHIPPING_PER_PALLET


_TYPICAL_MILES: dict[str, tuple[float, int]] = {}


def get_shipping_typical_miles(using: str = 'default') -> int:
    """
    Admin -> Assumptions ``buying_shipping_typical_miles``: the distance the shipping formula uses when
    a lot's city is unknown (register AUC-04). 0 (the default) = off: pallets x $ per pallet instead.
    Cached for a minute, since a bulk recompute asks for every lot.
    """
    now = timezone.now().timestamp()
    hit = _TYPICAL_MILES.get(using)
    if hit and now - hit[0] < 60:
        return hit[1]
    try:
        v = int(float(AppSetting.objects.using(using).get(key='buying_shipping_typical_miles').value or 0))
    except Exception:
        v = 0
    _TYPICAL_MILES[using] = (now, max(v, 0))
    return max(v, 0)


def shipping_estimate(
    auction: Auction,
    *,
    origin_miles: dict[str, int] | None = None,
    formula: dict[str, Any] | None = None,
    per_pallet_default: Decimal | None = None,
) -> dict[str, Any]:
    """
    Shipping when there is no override and no B-Stock quote for this listing:
    1. ``formula``: the distance formula (``services/shipping_formula.py``) when the lot has a
       pallet count and we know how far its city is;
    2. ``formula`` with ``distance='typical'``: the same formula at the Assumptions typical distance
       when we do not know how far the city is (only when that setting is above 0);
    3. ``pallets``: pallets x the Assumptions $ per pallet when we do not know the distance;
    4. ``rate``: the marketplace shipping rate x price when there is no pallet count.
    """
    est = estimate_for_auction(auction, origin_miles=origin_miles, formula=formula)
    if est is not None:
        return est
    pallets = auction.pallet_count or 0
    typical = get_shipping_typical_miles() if pallets > 0 else 0
    if typical > 0:
        formula = formula or get_shipping_formula()
        truckload = is_truckload(pallets, auction.shipment_type or '', formula)
        amount = formula_amount(pallets, float(typical), truckload, formula)
        error = Decimal(str((formula.get('typical_error') or {}).get('truckload' if truckload else 'ltl') or 0))
        return {
            'basis': 'formula',
            'distance': 'typical',
            'amount': amount,
            'mode': 'truckload' if truckload else 'ltl',
            'pallets': pallets,
            'miles': typical,
            'city': (auction.origin_city or '').strip(),
            'typical_error': error,
            'low': (amount * (1 - error)).quantize(CENT),
            'high': (amount * (1 + error)).quantize(CENT),
        }
    if pallets > 0:
        per = per_pallet_default if per_pallet_default is not None else get_shipping_per_pallet()
        return {
            'basis': 'pallets',
            'amount': (per * pallets).quantize(CENT),
            'pallets': pallets,
            'per_pallet': per,
            'city': (auction.origin_city or '').strip(),
        }
    mp = auction.marketplace
    ship_rate = (mp.default_shipping_rate if mp else None) or Decimal('0')
    price = auction.current_price or Decimal('0')
    return {'basis': 'rate', 'amount': (price * ship_rate).quantize(CENT), 'rate': ship_rate}


def get_priority_profit_weight(using: str = 'default') -> Decimal:
    """Admin > Assumptions ``buying_priority_profit_weight`` (0-1): profit's share of Priority."""
    try:
        v = Decimal(str(AppSetting.objects.using(using).get(key='buying_priority_profit_weight').value))
    except Exception:
        return Decimal('0.5')
    return min(Decimal('1'), max(Decimal('0'), v))


def get_priority_speed_weight(using: str = 'default') -> Decimal:
    """Admin > Assumptions ``buying_priority_speed_weight`` (0-1): sell speed's share of Priority."""
    try:
        v = Decimal(str(AppSetting.objects.using(using).get(key='buying_priority_speed_weight').value))
    except Exception:
        return Decimal('0')
    return min(Decimal('1'), max(Decimal('0'), v))


def auction_speed_from_mix(weights: dict[str, Decimal], stats: dict[str, CategoryStats]) -> int | None:
    """
    1-99 speed for an auction: its category mix x each category's 30-day sell-through
    (``CategoryStats.sell_through_30_pct``). A category without a rate takes the average of
    the known ones. None when there is no mix or no rate at all.
    """
    if not weights:
        return None
    known = [row.sell_through_30_pct for row in stats.values() if getattr(row, 'sell_through_30_pct', None) is not None]
    if not known:
        return None
    fallback = sum(known, Decimal('0')) / len(known)
    total = Decimal('0')
    for cat, w in weights.items():
        row = stats.get(str(cat))
        pct = getattr(row, 'sell_through_30_pct', None) if row is not None else None
        total += w * (pct if pct is not None else fallback)
    return max(1, min(99, int(total.quantize(Decimal('1'), rounding=ROUND_HALF_UP))))


def profit_score(profitability_ratio: Decimal | None) -> int | None:
    """
    1-99 from profit / all-in cost: 0 or less is 1, a 50% return is 50, doubling the money
    (the 2x profit goal) or better is 99.
    """
    if profitability_ratio is None:
        return None
    return max(1, min(99, int((Decimal('100') * profitability_ratio).quantize(Decimal('1'), rounding=ROUND_HALF_UP))))


def compute_priority(
    need: int,
    profitability_ratio: Decimal | None,
    *,
    has_mix: bool,
    weight: Decimal | None = None,
    speed: int | None = None,
    speed_weight: Decimal | None = None,
) -> tuple[int, str]:
    """
    ``(priority, basis)``. basis ``need_profit``: need and profit score blended by the weight.
    basis ``need_only``: no category mix, so revenue (and profit) is not known; Priority is
    Need, which is itself filled in as 50 (register AUC-03).
    With a speed (1-99) and a speed weight above 0, speed takes its share from Need;
    if profit + speed weights pass 1 they are scaled down to sum to 1.
    """
    score = profit_score(profitability_ratio)
    if not has_mix or score is None:
        return need, 'need_only'
    w = get_priority_profit_weight() if weight is None else weight
    s = Decimal('0')
    if speed is not None:
        s = get_priority_speed_weight() if speed_weight is None else speed_weight
    if w + s > 1:
        w, s = w / (w + s), s / (w + s)
    blended = (Decimal('1') - w - s) * Decimal(need) + w * Decimal(score)
    if s > 0:
        blended += s * Decimal(speed)
    return max(1, min(99, int(blended.quantize(Decimal('1'), rounding=ROUND_HALF_UP)))), 'need_profit'


def cost_sources(auction: Auction) -> dict[str, Any]:
    """
    Where fees and shipping come from, for the detail page and max bid:
    ``fee_rate_applied`` / ``shipping_rate_applied`` are the rates that scale with the bid
    (None when the amount is fixed: an override, a B-Stock quote, or a per-pallet estimate),
    ``shipping_source`` is ``override`` | ``quote`` | ``estimate``, and ``shipping_estimate``
    (estimate only) says how it was worked out, as strings for JSON.
    """
    mp = auction.marketplace
    fee_rate = (mp.default_fee_rate if mp else None) or Decimal('0')
    if auction.shipping_override is not None:
        shipping_source = 'override'
    elif auction.shipping_quote is not None:
        shipping_source = 'quote'
    else:
        shipping_source = 'estimate'
    estimate = None
    ship_rate_applied = None
    if shipping_source == 'estimate':
        est = shipping_estimate(auction)
        if est['basis'] == 'rate':
            ship_rate_applied = str(est['rate'])
        estimate = {k: (str(v) if isinstance(v, Decimal) else v) for k, v in est.items()}
    return {
        'fee_rate_applied': None if auction.fees_override is not None else str(fee_rate),
        'shipping_rate_applied': ship_rate_applied,
        'shipping_source': shipping_source,
        'shipping_estimate': estimate,
    }


def _fees_shipping_total_cost(
    auction: Auction,
    *,
    origin_miles: dict[str, int] | None = None,
    formula: dict[str, Any] | None = None,
    per_pallet_default: Decimal | None = None,
) -> tuple[Decimal, Decimal, Decimal]:
    price = auction.current_price or Decimal('0')
    mp = auction.marketplace
    fee_rate = (mp.default_fee_rate if mp else None) or Decimal('0')

    if auction.fees_override is not None:
        fees = auction.fees_override.quantize(CENT)
    else:
        fees = (price * fee_rate).quantize(CENT)

    if auction.shipping_override is not None:
        shipping = auction.shipping_override.quantize(CENT)
    elif auction.shipping_quote is not None:
        # B-Stock's own freight quote: a fixed amount, whatever the bid.
        shipping = auction.shipping_quote.quantize(CENT)
    else:
        shipping = shipping_estimate(
            auction, origin_miles=origin_miles, formula=formula, per_pallet_default=per_pallet_default
        )['amount']

    handling = handling_costs(auction)
    total_cost = (price + fees + shipping + handling['labor'] + handling['disposal']).quantize(CENT)
    return fees, shipping, total_cost


def _bid_rates(
    auction: Auction,
    *,
    origin_miles: dict[str, int] | None = None,
    formula: dict[str, Any] | None = None,
    per_pallet_default: Decimal | None = None,
) -> tuple[Decimal | None, Decimal | None]:
    """(fee rate, shipping rate) that grow with the bid; None where that cost is fixed."""
    mp = auction.marketplace
    fee_rate = None if auction.fees_override is not None else ((mp.default_fee_rate if mp else None) or Decimal('0'))
    ship_rate = None
    if auction.shipping_override is None and auction.shipping_quote is None:
        est = shipping_estimate(auction, origin_miles=origin_miles, formula=formula, per_pallet_default=per_pallet_default)
        if est['basis'] == 'rate':
            ship_rate = est['rate']
    return fee_rate, ship_rate


def _price_fields(
    auction: Auction,
    effective_rev: Decimal,
    fees: Decimal,
    shipping: Decimal,
    **estimate_kwargs: Any,
) -> None:
    """Phase 5: set ``price_target`` and ``expected_close`` (saved by the caller)."""
    fee_rate, ship_rate = _bid_rates(auction, **estimate_kwargs)
    handling = handling_costs(auction)
    auction.price_target = price_target(
        auction,
        effective_revenue=effective_rev,
        fees=fees,
        shipping=shipping,
        fee_rate=fee_rate,
        ship_rate=ship_rate,
        extra_fixed=handling['labor'] + handling['disposal'],
    )
    auction.expected_close = expected_close(auction)


def recompute_auction_full(
    auction: Auction,
    *,
    stats: dict[str, CategoryStats] | None = None,
    origin_miles: dict[str, int] | None = None,
    formula: dict[str, Any] | None = None,
    per_pallet_default: Decimal | None = None,
    condition_shrink: dict[str, Decimal] | None = None,
) -> None:
    """Full recompute: revenue from mix × CategoryStats recovery_rate; need_score = auction need 1-99."""
    db = getattr(auction._state, 'db', None) or 'default'
    if stats is None:
        stats = load_category_stats_dict(using=db)
    if not stats:
        logger.warning('recompute_auction_full: no CategoryStats rows; valuation may be zero.')

    infer_auction_completed_from_end_time(auction)
    auction.refresh_from_db()
    if auction.has_manifest:
        compute_and_save_manifest_distribution(auction)
        auction.refresh_from_db()
    # Phase 4: match, flag and value the manifest line by line (only when it changed).
    try:
        if analyze_if_stale(auction, stats=stats):
            auction.refresh_from_db()
    except Exception:
        logger.exception('recompute_auction_full: manifest analysis failed for auction %s', auction.pk)
    # The Auctions page's own pricing of the same lines (2026-12-24): its max bid comes from this.
    try:
        from apps.buying.services.lot_review import review_if_stale

        review_if_stale(auction)
    except Exception:
        logger.exception('recompute_auction_full: lot review failed for auction %s', auction.pk)

    weights = _mix_for_auction(auction)
    retail_manifest = _manifest_retail_sum(auction)
    if auction.has_manifest and retail_manifest > 0:
        retail_base = retail_manifest
    else:
        retail_base = auction.total_retail_value or Decimal('0')

    est_rev = Decimal('0')
    if auction.analysis_revenue is not None and auction.analysis_revenue > 0:
        # Truck value v2: line by line, from matched products' own sales where we have them.
        est_rev = auction.analysis_revenue
    elif retail_base > 0 and weights:
        for cat, w in weights.items():
            rate = _recovery_rate_for_category(stats, cat)
            est_rev += retail_base * w * rate
    # What this seller's finished trucks really made against the prediction (R-062; 1.0 until
    # fit_seller_factors --save), then the report cards' calibration for what is left.
    factor, _ = seller_factor(auction)
    est_rev = (est_rev * factor * get_revenue_calibration()).quantize(Decimal('0.01'))

    fees, shipping, total_cost = _fees_shipping_total_cost(
        auction, origin_miles=origin_miles, formula=formula, per_pallet_default=per_pallet_default
    )

    if condition_shrink is None:
        condition_shrink = get_condition_shrink(using=db)
    shrink, _ = shrink_for(
        auction.shrinkage_override, auction.condition_summary,
        get_global_shrinkage(using=db), condition_shrink,
    )
    base_rev_for_eff = auction.revenue_override if auction.revenue_override is not None else est_rev
    effective_rev = (base_rev_for_eff * (Decimal('1') - shrink)).quantize(Decimal('0.01'))

    est_profit = (effective_rev - total_cost).quantize(Decimal('0.01'))

    if total_cost > 0:
        profitability_ratio = (est_profit / total_cost).quantize(Decimal('0.0001'))
    else:
        profitability_ratio = None

    need_val = _auction_need_from_mix(weights, stats)
    _price_fields(
        auction, effective_rev, fees, shipping,
        origin_miles=origin_miles, formula=formula, per_pallet_default=per_pallet_default,
    )

    auction.estimated_revenue = est_rev
    auction.estimated_fees = fees
    auction.estimated_shipping = shipping
    auction.estimated_total_cost = total_cost
    auction.profitability_ratio = profitability_ratio
    auction.need_score = need_val
    auction.est_profit = est_profit

    if not auction.priority_override:
        auction.priority, _ = compute_priority(
            need_val, profitability_ratio, has_mix=bool(weights), speed=auction_speed_from_mix(weights, stats)
        )

    auction.save(
        update_fields=[
            'estimated_revenue',
            'estimated_fees',
            'estimated_shipping',
            'estimated_total_cost',
            'profitability_ratio',
            'need_score',
            'priority',
            'est_profit',
            'status',
            'price_target',
            'expected_close',
        ]
    )


def recompute_auction_lightweight(
    auction: Auction,
    *,
    stats: dict[str, CategoryStats],
    shrink_global: Decimal,
    origin_miles: dict[str, int] | None = None,
    formula: dict[str, Any] | None = None,
    per_pallet_default: Decimal | None = None,
    condition_shrink: dict[str, Decimal] | None = None,
) -> None:
    """Fees/shipping/cost, est_profit from stored revenue line; refresh need_score and priority."""
    infer_auction_completed_from_end_time(auction)
    auction.refresh_from_db()

    fees, shipping, total_cost = _fees_shipping_total_cost(
        auction, origin_miles=origin_miles, formula=formula, per_pallet_default=per_pallet_default
    )

    if condition_shrink is None:
        condition_shrink = get_condition_shrink()
    shrink, _ = shrink_for(auction.shrinkage_override, auction.condition_summary, shrink_global, condition_shrink)
    base_rev = auction.revenue_override if auction.revenue_override is not None else (auction.estimated_revenue or Decimal('0'))
    effective_rev = (base_rev * (Decimal('1') - shrink)).quantize(Decimal('0.01'))
    est_profit = (effective_rev - total_cost).quantize(Decimal('0.01'))

    if total_cost > 0:
        profitability_ratio = (est_profit / total_cost).quantize(Decimal('0.0001'))
    else:
        profitability_ratio = None

    weights = _mix_for_auction(auction)
    need_val = _auction_need_from_mix(weights, stats)
    _price_fields(
        auction, effective_rev, fees, shipping,
        origin_miles=origin_miles, formula=formula, per_pallet_default=per_pallet_default,
    )

    auction.estimated_fees = fees
    auction.estimated_shipping = shipping
    auction.estimated_total_cost = total_cost
    auction.profitability_ratio = profitability_ratio
    auction.need_score = need_val
    auction.est_profit = est_profit

    if not auction.priority_override:
        auction.priority, _ = compute_priority(
            need_val, profitability_ratio, has_mix=bool(weights), speed=auction_speed_from_mix(weights, stats)
        )

    auction.save(
        update_fields=[
            'estimated_fees',
            'estimated_shipping',
            'estimated_total_cost',
            'profitability_ratio',
            'need_score',
            'priority',
            'est_profit',
            'status',
            'price_target',
            'expected_close',
        ]
    )


def recompute_auction_valuation(
    auction: Auction,
    need_rows: list[dict[str, Any]] | None = None,
    *,
    stats: dict[str, CategoryStats] | None = None,
) -> None:
    """Backward-compatible name: full recompute (``need_rows`` ignored)."""
    recompute_auction_full(auction, stats=stats)


def recompute_all_open_auctions() -> int:
    """Full recompute for open/closing, non-archived auctions."""
    stats = load_category_stats_dict()
    condition_shrink = get_condition_shrink()
    origin_miles = load_origin_miles()
    formula = get_shipping_formula()
    per_pallet = get_shipping_per_pallet()
    qs = (
        Auction.objects.filter(status__in=[Auction.STATUS_OPEN, Auction.STATUS_CLOSING], archived_at__isnull=True)
        .select_related('marketplace')
    )
    n = 0
    for a in qs.iterator(chunk_size=200):
        recompute_auction_full(
            a,
            stats=stats,
            origin_miles=origin_miles,
            formula=formula,
            per_pallet_default=per_pallet,
            condition_shrink=condition_shrink,
        )
        n += 1
    return n


def recompute_active_auctions_lightweight() -> int:
    """Lightweight recompute: active (non-archived) open/closing with future end_time."""
    stats = load_category_stats_dict()
    shrink = get_global_shrinkage()
    condition_shrink = get_condition_shrink()
    origin_miles = load_origin_miles()
    formula = get_shipping_formula()
    per_pallet = get_shipping_per_pallet()
    now = timezone.now()
    qs = (
        Auction.objects.filter(
            archived_at__isnull=True,
            status__in=[Auction.STATUS_OPEN, Auction.STATUS_CLOSING],
            end_time__gte=now,
        )
        .select_related('marketplace')
    )
    n = 0
    for a in qs.iterator(chunk_size=200):
        recompute_auction_lightweight(
            a,
            stats=stats,
            shrink_global=shrink,
            origin_miles=origin_miles,
            formula=formula,
            per_pallet_default=per_pallet,
            condition_shrink=condition_shrink,
        )
        n += 1
    return n


def run_ai_estimate_for_swept_auctions(auction_ids: list[int]) -> dict[str, Any]:
    """AI category estimate for swept auctions without a manifest mix; skips auctions that already have AI estimates."""
    from apps.buying.services.ai_title_category_estimate import estimate_batch

    if not auction_ids:
        return {'considered': 0, 'estimated': 0}
    ids = list(dict.fromkeys(auction_ids))
    qs = Auction.objects.filter(pk__in=ids).filter(
        status__in=[Auction.STATUS_OPEN, Auction.STATUS_CLOSING],
        archived_at__isnull=True,
    )
    need: list[int] = []
    for a in qs.order_by('-last_updated_at'):
        m = a.manifest_category_distribution
        if isinstance(m, dict) and len(m) > 0:
            continue
        ai = a.ai_category_estimates
        if isinstance(ai, dict) and len(ai) > 0:
            continue
        need.append(a.pk)
    if not need:
        return {'considered': len(ids), 'estimated': 0}
    return estimate_batch(need)
