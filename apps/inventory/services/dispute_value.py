"""What a dispute is worth (Dash Update #238, Bill 2026-11-30; replaces D7). One rule, one place.

    Dispute value = price paid x (disputed % - 5%), never below $0

- **Price paid** = the bid (``PurchaseOrder.purchase_cost``). No shipping, no fees.
- **MSRP** = the seller's own, from their manifest file, never one we changed or filled in (``seller_msrp``; Bill 11-30).
- **Disputed %** = disputed retail / manifest retail.
- **Disputed retail** = the sum of the lines' Disputed values: units x MSRP x the line's %.
- **A line's %**: not received 100%; damaged 85%; a partial-damage line its own %, never above 85%.
- **Not as described**: units marked so, or the whole line when our retail for a line is more than 30% below the seller's MSRP, the item they listed did not come,
  so it counts like not received, at 100% of the MSRP they listed (Bill 11-30: "if we change retail by more than 30%
  DOWN it is the same as missing"). A person marking the line "Not as described, minor" wins over the 30%.

The 5% (``truck_refund_deductible``), the 85% (``truck_dispute_damaged_pct``) and the 30%
(``truck_dispute_retail_cut_pct``) are settings. Read by the Processing
header and Close the truck (``truck_plan.dispute_numbers``), the Truck page (``truck_finalize.truck_report``) and the
B-Stock dispute (``bstock_disputes``).

A dispute keeps its own list of lines taken off (``BStockDispute.removed_lines``); ``removed`` below is that list as
(manifest row id, issue key) pairs. Taking a line off changes nothing in Processing.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Callable, Iterable

from apps.core.models import AppSetting

FIRST_PCT_KEY = 'truck_refund_deductible'
DAMAGED_PCT_KEY = 'truck_dispute_damaged_pct'
DEFAULT_FIRST_PCT = Decimal('0.05')
DEFAULT_DAMAGED_PCT = Decimal('0.85')
RETAIL_CUT_KEY = 'truck_dispute_retail_cut_pct'
DEFAULT_RETAIL_CUT = Decimal('0.30')

# The problems a manifest line can have: three by their ``truck_lines`` key, and LISTED (not as listed, see above).
MISSING, BROKEN, PARTIAL, LISTED = 'missing', 'broken', 'disputed', 'listed'
ISSUE_KEYS = (MISSING, LISTED, BROKEN, PARTIAL)

Removed = set[tuple[int, str]] | frozenset[tuple[int, str]]

_ZERO = Decimal('0')
_CENT = Decimal('0.01')


def _fraction_setting(key: str, default: Decimal) -> Decimal:
    try:
        value = Decimal(str(AppSetting.objects.get(key=key).value))
    except (AppSetting.DoesNotExist, ArithmeticError, TypeError, ValueError):
        return default
    return default if value < 0 or value > 1 else value


def first_pct() -> Decimal:
    """The first share of the manifest, never paid back (5%)."""
    return _fraction_setting(FIRST_PCT_KEY, DEFAULT_FIRST_PCT)


def damaged_pct() -> Decimal:
    """The share of MSRP a damaged line is disputed at, and the most a partly damaged one can be (85%)."""
    return _fraction_setting(DAMAGED_PCT_KEY, DEFAULT_DAMAGED_PCT)


def retail_cut() -> Decimal:
    """How far our retail may be below the seller's MSRP before the line counts as not as listed (30%)."""
    return _fraction_setting(RETAIL_CUT_KEY, DEFAULT_RETAIL_CUT)


def not_as_listed(line: dict[str, Any], cut: Decimal) -> bool:
    """Our retail for the line is more than ``cut`` below the seller's own MSRP, and nobody marked that as minor."""
    if line.get('minor_difference'):
        return False
    theirs, ours = line.get('seller_msrp'), line.get('our_retail')
    return bool(theirs and ours and ours < theirs * (1 - cut))


def dispute_value(*, price: Decimal | None, disputed_retail: Decimal, manifest_retail: Decimal | None,
                  first: Decimal) -> Decimal | None:
    """Price paid x (disputed % - first %), never below $0. ``None`` when the price or the manifest retail is unknown."""
    if price is None or manifest_retail is None or manifest_retail <= 0:
        return None
    share = Decimal(disputed_retail) / Decimal(manifest_retail) - first
    return (Decimal(price) * max(_ZERO, share)).quantize(_CENT, rounding=ROUND_HALF_UP)


def sum_text(*, price: Decimal | None, pct: float | None, first: Decimal, value: Decimal | None) -> str:
    """The sum in plain numbers: "$2,802.00 x (32.6% - 5%) = $773.85"."""
    if price is None or pct is None or value is None:
        return ''
    return f'${price:,.2f} x ({pct:.1f}% - {float(first) * 100:g}%) = ${value:,.2f}'


def line_parts(line: dict[str, Any], *, damaged: Decimal, cut: Decimal) -> list[dict[str, Any]]:
    """A truck line's problems: key, units, % and value (``None`` when the line has no MSRP)."""
    units = line['units']
    ur = line['unit_retail']
    # A retail cut takes the whole line, whatever state the units that came are in.
    counts = {MISSING: units[MISSING], LISTED: line.get('listed_units', _ZERO), BROKEN: units[BROKEN], PARTIAL: line['partial_units']}
    if not_as_listed(line, cut):
        counts = {MISSING: units[MISSING], LISTED: units['expected'] - units[MISSING], BROKEN: _ZERO, PARTIAL: _ZERO}
    out = []
    for key in ISSUE_KEYS:
        n = counts[key]
        if n <= 0:
            continue
        if key in (MISSING, LISTED):
            pct = Decimal(1)
        elif key == BROKEN:
            pct = damaged
        else:
            pct = min(damaged, units[key] / n)
        # To the cent per line, so the total is the sum of what is shown.
        value = None if ur is None else (n * ur * pct).quantize(_CENT, rounding=ROUND_HALF_UP)
        out.append({'key': key, 'units': n, 'pct': pct, 'value': value})
    return out


def _dollars(raw: Any) -> Decimal | None:
    try:
        value = Decimal(str(raw).replace('$', '').replace(',', '').strip())
    except ArithmeticError:
        return None
    return value if value > 0 else None


def seller_msrp(order) -> dict[int, Decimal | None]:
    """Line number -> MSRP per unit on the seller's own manifest (``None`` = they gave none or $0).

    Empty when the order has no original file rows; then the manifest row's own retail stands.
    """
    from django.db.models.fields.json import KeyTextTransform

    from apps.inventory.models import PreprocessingRow

    headers = {str(h).strip().lower(): str(h) for h in (order.manifest_headers or [])}
    unit = headers.get('unit retail', 'Unit Retail')
    ext = headers.get('ext. retail', 'Ext. Retail')
    qty = headers.get('qty', 'Qty')
    out: dict[int, Decimal | None] = {}
    found = False
    for row in PreprocessingRow.objects.filter(purchase_order=order).annotate(
        seller_unit=KeyTextTransform(unit, 'raw_row'), seller_ext=KeyTextTransform(ext, 'raw_row'),
        seller_qty=KeyTextTransform(qty, 'raw_row'),
    ).values_list('row_number', 'seller_unit', 'seller_ext', 'seller_qty'):
        n, unit_raw, ext_raw, qty_raw = row
        found = found or unit_raw is not None or ext_raw is not None
        value = _dollars(unit_raw)
        if value is None and (whole := _dollars(ext_raw)) is not None and (units := _dollars(qty_raw)) is not None:
            value = (whole / units).quantize(_CENT, rounding=ROUND_HALF_UP)
        out[n] = value
    return out if found else {}


def our_retail(order) -> dict[int, Decimal]:
    """Manifest row id -> the retail Processing uses for it (as prep or a processor set it)."""
    from apps.inventory.models import ProcessingRow

    return {
        row_id: retail for row_id, retail in ProcessingRow.objects.filter(
            purchase_order=order, manifest_row_id__isnull=False, unit_retail__isnull=False,
        ).values_list('manifest_row_id', 'unit_retail')
    }


def removed_keys(dispute) -> set[tuple[int, str]]:
    """The lines taken off a dispute, as (manifest row id, issue key)."""
    out = set()
    for entry in (dispute.removed_lines if dispute is not None else None) or []:
        try:
            out.add((int(entry['manifest_row_id']), str(entry['issue'])))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def newest_dispute(order):
    """The truck's dispute record: its newest one, or ``None``."""
    from apps.inventory.models import BStockDispute

    return BStockDispute.objects.filter(purchase_order=order).order_by('-created_at', '-pk').first()


def dispute_totals(order, lines: Iterable[dict[str, Any]], *, removed: Removed = frozenset(),
                   missing_units: Callable[[dict[str, Any]], Decimal] | None = None) -> dict[str, Any]:
    """Every number of the rule for one truck, from its ``truck_lines``.

    ``removed``: lines left out. ``missing_units``: how many of a line's units count as not received (default: all).
    """
    first, damaged, cut = first_pct(), damaged_pct(), retail_cut()
    parts = {k: {'units': _ZERO, 'retail': _ZERO, 'value': _ZERO} for k in ISSUE_KEYS}
    manifest_retail = _ZERO
    lines_without_retail = 0
    for line in lines:
        ur = line['unit_retail']
        if ur is None:
            lines_without_retail += 1
        else:
            manifest_retail += line['units']['manifest'] * ur
        counted = line
        if missing_units is not None:
            counted = {**line, 'units': {**line['units'], MISSING: missing_units(line)}}
        for part in line_parts(counted, damaged=damaged, cut=cut):
            if (line['manifest_row_id'], part['key']) in removed:
                continue
            bucket = parts[part['key']]
            bucket['units'] += part['units']
            if ur is not None:
                bucket['retail'] += part['units'] * ur
                bucket['value'] += part['value']
    if not manifest_retail and order.retail_value:
        manifest_retail = order.retail_value
    disputed_retail = sum((p['value'] for p in parts.values()), _ZERO)
    price = order.purchase_cost
    value = dispute_value(price=price, disputed_retail=disputed_retail, manifest_retail=manifest_retail, first=first)
    pct = round(float(disputed_retail) * 100 / float(manifest_retail), 1) if manifest_retail else None
    return {
        'parts': parts,
        'units': sum((p['units'] for p in parts.values()), _ZERO),
        'manifest_retail': manifest_retail or None,
        'disputed_retail': disputed_retail,
        'disputed_pct': pct,
        'price': price,
        'first_pct': first,
        'damaged_pct': damaged,
        'first_retail': first * manifest_retail,
        'value': value,
        'sum': sum_text(price=price, pct=pct, first=first, value=value),
        'lines_without_retail': lines_without_retail,
    }
