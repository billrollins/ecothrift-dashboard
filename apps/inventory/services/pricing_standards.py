"""
Pricing standards (Dash Update #180, owner 2026-11-16; worked example: truck WLMRT-O8T-R7L5, PO 428).

**1. Commodity.** Something people buy again and again, new and sealed, with a store price they know (batteries,
diapers, wipes, laundry, cleaners, trash bags, motor oil, printer paper). One steady price: a share of retail, 65% for
a name brand, 55% for a store brand (Great Value, Equate, SuperTech, Parent's Choice). Never marked down; if it sits
60 days it was not a commodity (the "Sat 60 days" list asks).

- **The mark** is ``Product.price_standard`` (name_brand, store_brand, no, or '' not decided). Only a person sets it:
  at check-in (Confirm / Not one), on the truck preview (Apply confirms the matched products) or on the Sat 60 days
  list (Not a commodity).
- **The suggestion** (``suggest``) comes from the PO 428 keyword rules: the commodity words of classes S1 and S2 and
  the store brands. It is worked out each time and never stored.
- **The price** (``commodity_price``) is retail x the share, rounded the house way (``money``).

**2. Deep stock: retired (#257, Bill 2026-12-07).** The old step (10% of retail off every two weeks for a deep stack
not on pace) was a markdown, and nothing is ever marked down: a Price only drops through ThriftBucks. Deep stock is
priced at Preprocessing instead (Type x Few/Deep, ``apps/prep_steps/services/rules.py``). It was never used in prod.

**Owner settings** (AppSetting, Settings → Inventory; defaults below until the owner saves one): ``SETTINGS``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from django.db import transaction
from django.db.models.functions import Coalesce
from django.utils import timezone

NAME_BRAND = 'name_brand'
STORE_BRAND = 'store_brand'
NOT_ONE = 'no'
COMMODITY = (NAME_BRAND, STORE_BRAND)
MARKS = ('', NAME_BRAND, STORE_BRAND, NOT_ONE)

# key -> (default, low, high). Shares are 0-1; days and units whole numbers.
SETTINGS: dict[str, tuple[Any, Any, Any]] = {
    'pricing_commodity_name_share': (0.65, 0.05, 1.0),
    'pricing_commodity_store_share': (0.55, 0.05, 1.0),
    'pricing_commodity_sit_days': (60, 1, 3650),
}

LABELS = {
    NAME_BRAND: 'Commodity, name brand',
    STORE_BRAND: 'Commodity, store brand',
    NOT_ONE: 'Not a commodity',
    '': 'Not decided',
}


class StandardError(ValueError):
    """The request can't be done; the message is for the person."""


@dataclass(frozen=True)
class Standards:
    name_share: Decimal
    store_share: Decimal
    sit_days: int

    def share(self, mark: str) -> Decimal | None:
        return {NAME_BRAND: self.name_share, STORE_BRAND: self.store_share}.get(mark)

    def as_dict(self) -> dict[str, Any]:
        return {
            'name_share': float(self.name_share), 'store_share': float(self.store_share), 'sit_days': self.sit_days,
        }


def standards() -> Standards:
    """The owner's numbers: a saved AppSetting, else the default; a value out of range falls back to the default."""
    from apps.core.models import AppSetting

    saved = dict(AppSetting.objects.filter(key__in=list(SETTINGS)).values_list('key', 'value'))
    v: dict[str, Any] = {}
    for key, (default, low, high) in SETTINGS.items():
        raw = saved.get(key, default)
        try:
            num = float(raw)
        except (TypeError, ValueError):
            num = float(default)
        if not (low <= num <= high):
            num = float(default)
        v[key] = num
    share = lambda k: Decimal(str(round(v[k], 4)))  # noqa: E731
    days = lambda k: int(round(v[k]))  # noqa: E731
    return Standards(
        name_share=share('pricing_commodity_name_share'), store_share=share('pricing_commodity_store_share'),
        sit_days=days('pricing_commodity_sit_days'),
    )


# -- money ------------------------------------------------------------------------------------------------------
def _unit(retail: Decimal, price: Decimal) -> Decimal:
    """The house rounding step (PO 428): retail under $1 -> 25 cents; a price under $10 -> 50 cents; else $1."""
    if retail < 1:
        return Decimal('0.25')
    if price < 10:
        return Decimal('0.50')
    return Decimal('1')


def money(price: Decimal, retail: Decimal) -> Decimal:
    """Round a price the house way, never below the smallest step."""
    unit = _unit(retail, price)
    out = (price / unit).quantize(Decimal('1'), rounding=ROUND_HALF_UP) * unit
    return max(out, unit).quantize(Decimal('0.01'))


def money_up(price: Decimal, retail: Decimal) -> Decimal:
    """Round up to the house step (a floor is never rounded below itself)."""
    unit = _unit(retail, price)
    out = (price / unit).quantize(Decimal('1'), rounding=ROUND_CEILING) * unit
    return max(out, unit).quantize(Decimal('0.01'))


def _dec(value: Any) -> Decimal | None:
    if value is None or value == '':
        return None
    try:
        d = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return d if d.is_finite() and d > 0 else None


def commodity_price(mark: str, retail: Any, s: Standards | None = None) -> Decimal | None:
    """The steady price of a commodity: retail x its share, rounded. None when not a commodity or no retail."""
    s = s or standards()
    share, r = s.share(mark), _dec(retail)
    if share is None or r is None:
        return None
    return money(r * share, r)


# -- the suggestion (PO 428 rules) --------------------------------------------------------------------------------
# Not commodities even when a word below matches: unknown lots, off season, Christmas, toys (the PO 428 classes
# that came first), winter goods whose words overlap (carbon monoxide hit "carb"), and durable goods that carry a
# consumable's word or brand (a Clorox broom, a litter box, a battery-powered sprayer, a toilet handle).
_NOT = re.compile(
    r'unidentified|unknown|mystery|miscellaneous item|assorted|value pack|'
    r'\bfan\b|charcoal grill|insect|repellent|\bdeet\b|wasp|hornet|\bpest|weed|roundup|crabgrass|citronella|'
    r'torch fuel|lighter fluid|life vest|swim|sunscreen|\bspf\b|refrigerant|r-134a|garden|fishing|camping|\bpool\b|'
    r'christmas|santa|grinch|nutcracker|gingerbread|gift wrap|gift bag|festive|'
    r'pokemon|plush|lego|hot wheels|barbie|board game|\bdoll|playset|\btoys?\b|action figure|skibidi|'
    r'carbon monoxide|space heater|beanie|throw blanket|slipper|umbrella|wiper blade|'
    r'battery[- ](powered|operated)|\b\d{2,3}v\b|battery replacement|replacement battery|charger|'
    r'\b(brush|broom|dustpan|scrubber|bucket|caddy|dispenser|holder|organizer|rack|curtain|rod|handle|'
    r'litter box|vehicle|blaster|sprayer|mop|lamp|light)\b'
)
# Store brands: the owner's list (Walmart), plus the other big stores' own consumable brands we buy.
_STORE = re.compile(
    r"great value|\bgv\b|equate|\beq\b|super ?tech|parent.?s choice|"
    r"\bup ?& ?up\b|market pantry|amazon basics|kirkland|member.?s mark"
)
# Commodity words: classes S1 and S2 of the PO 428 rules (hand_prices.py), as approved on that truck; a few loose
# ones made precise after a check on other trucks ("toilet" -> toilet paper/bowl, "pads" -> maxi pads, "battery"
# -> batteries and 9V/coin cells, "shout" dropped).
_COMMODITY = re.compile(
    r'\btide\b|\bgain\b|downy|diaper|training pants|easy ups|goodnites|disposable underwear|baby wipes|'
    r'wipes 900|wipes 800|wipes 1008|batteries|\b(aa|aaa|9v|cr\d{4}|2032)\b.*batter|trash bags|hammermill|'
    r'copy paper|copy and print|filtrete|mobil 1|royal purple|motor oil|oil filter|\balways\b|tampax|tampons|'
    r'kotex|\bpoise\b|maxi pads|assurance|flushable|'
    r'arm & hammer|woolite|\bxtra\b|purex|\bbounce\b|laundry|clorox|lysol|pine-sol|fabuloso|pinalen|\bajax\b|'
    r'\bdawn\b|palmolive|cascade|\bfinish\b|magic eraser|swiffer|scotch-brite|brillo|chinet|napkins|febreze|'
    r'bleach|oxiclean|drano|windex|pledge|soft scrub|bar keeper|lime-a-way|mrs\. meyer|\bzep\b|formula 409|'
    r'toilet paper|toilet bowl|bath tissue|facial tissue|paper towels?|disinfect|cleaner|glade|air wick|renuzit|'
    r'air freshener|dish soap|rinse aid|dryer sheets|fabric softener|stain remover|odor (remover|eliminator)|'
    r'diesel exhaust|diesel treatment|fuel treatment|sea foam|\bstp\b|valvoline|wd-?40|antifreeze|coolant|'
    r'washer fluid|cat litter|\blitter\b|sprayway|scrub(bing)? sponges?|kitchen sponges?|scour daddy|scrub daddy|brake fluid|gear oil|degreaser|pads with wings|'
    r'scented wipes|dusting spray'
)


def suggest(title: str, brand: str = '') -> str:
    """name_brand, store_brand, or '' (no suggestion) from the words of a title and brand."""
    text = f'{title or ""} | {brand or ""}'.lower()
    if not text.strip(' |') or _NOT.search(text):
        return ''
    store = bool(_STORE.search(text))
    if _COMMODITY.search(text):
        return STORE_BRAND if store else NAME_BRAND
    # Great Value, Equate, SuperTech and Parent's Choice are everyday consumables on their own.
    return STORE_BRAND if store else ''


# -- the mark -----------------------------------------------------------------------------------------------------
def mark(product, value: str) -> str:
    if value not in MARKS:
        raise StandardError('Choose name brand, store brand, or not a commodity.')
    if product.price_standard != value:
        product.price_standard = value
        product.save(update_fields=['price_standard', 'updated_at'])
    return value


def for_product(product, retail: Any = None) -> dict[str, Any]:
    """What the check-in line needs: the mark, the suggestion while undecided, and the steady price."""
    s = standards()
    stored = product.price_standard or ''
    suggestion = suggest(product.title, product.brand) if stored == '' else ''
    use = stored if stored in COMMODITY else suggestion
    price = commodity_price(use, retail, s) if use else None
    share = s.share(use) if use else None
    return {
        'product_id': product.pk, 'standard': stored, 'suggested': suggestion,
        'label': LABELS.get(use or stored, ''), 'share': float(share) if share is not None else None,
        'price': str(price) if price is not None else None,
    }


# -- sat too long -------------------------------------------------------------------------------------------------
def _floor_day():
    return Coalesce('listed_at', 'checked_in_at', 'created_at')


def sat_too_long(today: date | None = None, limit: int = 200) -> list[dict[str, Any]]:
    """Commodities with units on the shelf longer than the sit days: "was it a commodity?"."""
    from apps.inventory.models import Item

    s = standards()
    today = today or timezone.localdate()
    cutoff = timezone.make_aware(datetime.combine(today - timedelta(days=s.sit_days), time.min))
    rows: dict[int, dict[str, Any]] = {}
    qs = (Item.objects.filter(status='on_shelf', product__price_standard__in=COMMODITY)
          .annotate(day=_floor_day()).filter(day__lt=cutoff)
          .values('product_id', 'product__title', 'product__brand', 'product__product_number',
                  'product__price_standard', 'day', 'price'))
    for r in qs:
        pid = r['product_id']
        d = timezone.localtime(r['day']).date()
        row = rows.setdefault(pid, {
            'product_id': pid, 'title': r['product__title'], 'brand': r['product__brand'],
            'product_number': r['product__product_number'] or '', 'standard': r['product__price_standard'],
            'units': 0, 'oldest_days': 0, 'price_total': Decimal('0'),
        })
        row['units'] += 1
        row['oldest_days'] = max(row['oldest_days'], (today - d).days)
        row['price_total'] += Decimal(r['price'] or 0)
    out = sorted(rows.values(), key=lambda x: (-x['oldest_days'], x['title']))[:limit]
    for r in out:
        r['price_total'] = str(r['price_total'])
    return out


# -- the truck (manifest stage) -----------------------------------------------------------------------------------
def _truck_rows(po_id: int):
    from apps.inventory.models import ProcessingRow

    return (ProcessingRow.objects.filter(purchase_order_id=po_id, qty_dispositioned=0)
            .select_related('matched_product', 'manifest_row').order_by('row_number', 'split_seq', 'pk'))


def truck(po_id: int) -> dict[str, Any]:
    """Rows of an order not yet checked in that the standard prices: marked products first, then suggestions."""
    s = standards()
    out = []
    for row in _truck_rows(po_id):
        product = row.matched_product
        stored = (product.price_standard or '') if product else ''
        if stored == NOT_ONE:
            continue
        if stored in COMMODITY:
            use, source = stored, 'product'
        else:
            use, source = suggest(row.title, row.brand), 'suggested'
            if not use and product is not None:
                use = suggest(product.title, product.brand)
        if not use:
            continue
        price = commodity_price(use, row.unit_retail, s)
        if price is None:
            continue
        now = row.shelf_price if row.shelf_price is not None else row.final_price
        out.append({
            'id': row.pk, 'row_number': row.row_number, 'title': row.title, 'brand': row.brand,
            'quantity': row.quantity, 'retail': str(row.unit_retail), 'price_now': str(now) if now is not None else None,
            'price': str(price), 'standard': use, 'label': LABELS[use], 'source': source,
            'product_id': product.pk if product else None, 'product_title': product.title if product else '',
            'changes': now is None or Decimal(now) != price,
        })
    return {'standards': s.as_dict(), 'rows': out}


@transaction.atomic
def apply_truck(po_id: int, row_ids: list[int]) -> dict[str, Any]:
    """Write the standard price on the ticked rows (shelf and final price, the manifest line's proposed price) and
    confirm the mark on their matched products."""
    from apps.inventory.models import ManifestRow, ProcessingRow, Product

    wanted = {int(r) for r in row_ids}
    if not wanted:
        raise StandardError('Tick at least one line.')
    plan = {r['id']: r for r in truck(po_id)['rows'] if r['id'] in wanted}
    if not plan:
        raise StandardError('None of these lines can take a standard price now.')
    rows = list(ProcessingRow.objects.select_for_update(of=('self',)).filter(pk__in=list(plan)).select_related('manifest_row'))
    manifest, marks, s = [], {}, standards()
    for row in rows:
        r = plan[row.pk]
        price = Decimal(r['price'])
        note = f'{r["label"]}: {int(round(s.share(r["standard"]) * 100))}% of retail, holds steady'
        row.final_price = price
        row.shelf_price = price
        row.pricing_notes = (note if not row.pricing_notes else f'{note}. {row.pricing_notes}')[:2000]
        if row.manifest_row_id:
            m = row.manifest_row
            m.proposed_price = price
            manifest.append(m)
        if r['product_id']:
            marks.setdefault(r['standard'], set()).add(r['product_id'])
    ProcessingRow.objects.bulk_update(rows, ['final_price', 'shelf_price', 'pricing_notes'], batch_size=500)
    ManifestRow.objects.bulk_update(manifest, ['proposed_price'], batch_size=500)
    confirmed = 0
    for value, pids in marks.items():
        confirmed += Product.objects.filter(pk__in=pids, price_standard='').update(price_standard=value, updated_at=timezone.now())
    return {'priced': len(rows), 'confirmed': confirmed}
