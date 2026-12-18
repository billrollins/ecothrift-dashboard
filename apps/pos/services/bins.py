"""THE BINS (owner 2026-12-17, Dash Update #322; rulebook P10): a flushing mechanism. Stagnant stock goes into the pink
weekly bins and gets cheaper every day until it is free.

- **The week runs Friday to Thursday.** The price is a share of the item's Retail, "Weekend hold" (his pick 12-17):
  members 45 / 40 / 35 / 15 / 10 / 5 / 0 % Fri to Thu; non-members always 5 points of Retail more (Thu 5%).
- Whole dollars (half up) while the price is $1 or more; under $1 it is the exact cents (owner 12-17: "stay whole number
  until < 1"). Only members on Thursday pay $0. Not capped at the tag Price (owner 12-18). No Retail on the item: Retail counts as
  2 x the Price (so Friday's non-member price is the Price). (guessed 12-17)
- **The tag Price never changes** (nothing is ever marked down): the register takes the difference off as a store-sale
  line (``CartLine.sale_off``, label ``bins``), like Black Friday did.
- No ThriftBucks collected (``thriftplus.services.register._rewards`` skips bin items); final sale (no 3-day returns).
- The bin label's QR is ``BN-<SKU>``; the item comes off the website while it is in the bins.
- At most max(10, 10% of the units) of one product in the bins at a time (12-08).
"""
from __future__ import annotations

import logging
import math
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

PREFIX = 'BN-'
ZERO = Decimal('0.00')
CENT = Decimal('0.01')
NON_MEMBER_EXTRA = 5  # points of Retail a non-member pays over a member, every day

# Weekday (Mon=0) -> (label, member % of Retail). The week starts on Friday.
WEEK_ORDER = [4, 5, 6, 0, 1, 2, 3]
DAY_NAMES = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
MEMBER_PCT = {4: 45, 5: 40, 6: 35, 0: 15, 1: 10, 2: 5, 3: 0}


class BinError(Exception):
    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.code = code


def is_bin_code(code: str) -> bool:
    return (code or '').strip().upper().startswith(PREFIX)


def bin_code(item) -> str:
    return f'{PREFIX}{item.sku.upper()}'


def today() -> date:
    return timezone.localdate()


def base_retail(item) -> Decimal:
    """The Retail the bin price is a share of: the item's Retail, or 2 x its Price when it has none."""
    retail = item.retail if item.retail is not None else None
    if retail is not None and retail > 0:
        return Decimal(retail)
    return Decimal(item.price or 0) * 2


def percent(day: date, member: bool) -> int:
    pct = MEMBER_PCT[day.weekday()]
    return pct if member else pct + NON_MEMBER_EXTRA


def day_price(item, day: date | None = None, *, member: bool) -> Decimal:
    """One unit's bin price on ``day``: whole dollars from $1 up, exact cents under $1 (members free on Thursday)."""
    day = day or today()
    pct = percent(day, member)
    if pct <= 0:
        return ZERO
    exact = base_retail(item) * pct / Decimal('100')
    price = exact.quantize(CENT, rounding=ROUND_HALF_UP) if exact < 1 else exact.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    # No cap at the tag Price (owner 12-18: "it should not be like that"): the bin price is the share of Retail, even
    # when that is more than the item's Price.
    return price.quantize(CENT)


def week_start(day: date | None = None) -> date:
    """The Friday the bin week of ``day`` started."""
    day = day or today()
    return day - timedelta(days=(day.weekday() - 4) % 7)


def ladder(item) -> list[dict]:
    """The seven days Fri to Thu: day, member and non-member price (what the label prints and staff see)."""
    return [{'day': DAY_NAMES[wd], 'member': f'{day_price(item, _on(wd), member=True):.2f}',
             'non_member': f'{day_price(item, _on(wd), member=False):.2f}'} for wd in WEEK_ORDER]


def _on(weekday: int) -> date:
    start = week_start()
    return start + timedelta(days=WEEK_ORDER.index(weekday))


def money(value) -> str:
    """How a bin price reads (owner 12-17): "$12" from $1 up, "30¢" under $1, "FREE" at $0. Never ".00"."""
    d = Decimal(value)
    if d <= 0:
        return 'FREE'
    if d < 1:
        return f'{int((d * 100).to_integral_value(rounding=ROUND_HALF_UP))}¢'
    return f'${d.to_integral_value(rounding=ROUND_HALF_UP):,}'


def tag_data(item) -> dict:
    """What the print server's ``bin`` tag draws (label F, 1.5 x 1, pink stock): title, Retail, WEEKLY, Fri-Thu with
    non-member and member prices, and the BN-<SKU> QR."""
    from apps.inventory.services.scan_code import tag_link

    title = item.product.title if item.product_id else item.sku
    retail = base_retail(item) if (item.retail or 0) > 0 else None
    return {
        'title': title,
        'retail': f'${retail:,.0f}' if retail is not None else '',
        'band': 'WEEKLY',
        'days': [[r['day'], money(r['non_member']), money(r['member'])] for r in ladder(item)],
        'qr': tag_link(bin_code(item)),
        'sku': item.sku,
    }


def find(code: str):
    """A scanned BN- code: its ``BinItem`` or None."""
    from apps.pos.models import BinItem

    code = (code or '').strip().upper()
    if not code.startswith(PREFIX):
        return None
    return BinItem.objects.select_related('item__product').filter(item__sku__iexact=code[len(PREFIX):]).first()


def units_of(item) -> int:
    """Unsold units of the item's product (the item itself counts); 1 for an item with no product."""
    from apps.inventory.models import Item

    if not item.product_id:
        return 1
    return Item.objects.filter(product_id=item.product_id).exclude(status='sold').count()


# The bin guidelines (owner 12-18: "We want to know if this is a good item to bin ... these should not BLOCK just be
# guidelines"). Dash marks the three it can tell from data; theft risk, fragile and 18+ are reminders on the page.
HIGH_PRICE = Decimal('50')    # "not a specialized or super high dollar item": a Price from $50 ... (guessed 12-18)
HIGH_RETAIL = Decimal('150')  # ... or a Retail from $150 (guessed 12-18)


def guide(item) -> dict:
    """What Dash can tell about the bin guidelines for ``item``. Facts for the converter's panel only: nothing here
    ever refuses a scan or a label.

    - ``condition``: the item's condition (``new`` goes against "not new if possible"; ``unknown`` says nothing);
    - ``units``: unsold units of its product, the count the cap uses ("several identical"; 1 goes against it);
    - ``high``: ``price`` when the Price is $50 or more, else ``retail`` when the Retail is $150 or more, else ``''``.
    """
    price, retail = Decimal(item.price or 0), Decimal(item.retail or 0)
    return {
        'condition': item.condition or 'unknown',
        'units': units_of(item),
        'high': 'price' if price >= HIGH_PRICE else 'retail' if retail >= HIGH_RETAIL else '',
    }


def cap_for(item) -> tuple[int, int]:
    """(in the bins now, most allowed) for the item's product: max(10, 10% of its unsold units)."""
    from apps.inventory.models import Item
    from apps.pos.models import BinItem

    if not item.product_id:
        return 0, 10
    units = units_of(item)
    now = (BinItem.objects.filter(item__product_id=item.product_id).exclude(item__status='sold')
           .exclude(item_id=item.pk).count())
    return now, max(10, math.ceil(units * 0.10))


ON_PROBLEM = ('warn', 'new', 'anyway')


AGE_18 = 'AGE_18'


def convert(item, user, on_problem: str = 'warn', *, allow_18: bool = False):
    """Put ``item`` in THE BINS (weekly). Its Price stays; it leaves the website. Answers ``(row, how)``.

    An 18+ item (owner 12-18, #327: "Blockers that do stop before print and need a manual overide would be 18+ items")
    is refused with ``AGE_18`` whatever ``on_problem`` says, also with Print on scan. ``allow_18`` is the override:
    one tap by any staff member, and the item's history says who.

    A scan with a problem (owner 12-17: "when we need to get 500 items done errors like this with no work around are
    horrible"): the tag is already a pink bin tag, the item is marked sold (often wrong, owner 11-24), or the product is
    at its bin cap. ``on_problem`` says what to do:
    - ``warn``: refuse with the reason (nothing changes);
    - ``new``: a new item (new SKU) copied from it, same product, manifest line and order, checked in now, goes in the
      bins instead (the cap is not checked);
    - ``anyway``: this item goes in (or stays in) the bins and its label prints again (the cap is not checked).
    ``how`` is ``added``, ``new`` or ``anyway``. A consignment item or a White Elephant gift never goes in.
    """
    from apps.pos.models import BinItem, WrappedGift

    on_problem = on_problem if on_problem in ON_PROBLEM else 'warn'
    if item.source == 'consignment':
        raise BinError(f'{item.sku} is a consignment item; it cannot go in the bins.', 'ITEM_CONSIGNMENT')
    if WrappedGift.objects.filter(item=item).exists():
        raise BinError(f'{item.sku} is a White Elephant gift. Unwrap it first.', 'ITEM_WRAPPED')
    existing = BinItem.objects.filter(item=item).first()
    age_18 = is_18(item)
    # A label again for an 18+ item already in the bins was overridden when it went in; anything that adds stops.
    if age_18 and not allow_18 and (existing is None or on_problem == 'new'):
        raise BinError(f'{item.sku} is an 18+ item. It was not put in THE BINS.', AGE_18)
    problem = None
    if existing is not None:
        problem = BinError(f'{item.sku} is already in THE BINS.', 'ALREADY_IN')
    elif item.status == 'sold':
        problem = BinError(f'{item.sku} is marked sold.', 'ITEM_SOLD')
    else:
        now, most = cap_for(item)
        if now >= most:
            problem = BinError(f'THE BINS already hold {now} of this product (at most {most} at a time).', 'BINS_FULL')
    if problem is not None:
        if on_problem == 'warn':
            raise problem
        if on_problem == 'new' and problem.code != 'BINS_FULL':
            return _add(new_copy(item, user, why=str(problem)), user, override_18=age_18), 'new'
        if existing is not None:
            return existing, 'anyway'
        return _add(item, user, override_18=age_18), 'anyway'
    return _add(item, user, override_18=age_18), 'added'


def is_18(item) -> bool:
    """The item's product is on the 18+ list (marked in Preprocessing or Processing)."""
    from apps.thriftplus.services.restricted import is_18 as product_is_18

    return product_is_18(item.product_id)


def _add(item, user, *, override_18: bool = False):
    from apps.inventory.models import ItemHistory
    from apps.pos.models import BinItem

    with transaction.atomic():
        row = BinItem.objects.create(item=item, created_by=user)
        ItemHistory.objects.create(
            item=item, event_type='note', old_value='', new_value='THE BINS', created_by=user,
            note='Put in THE BINS (weekly): 18+ item, overridden' if override_18 else 'Put in THE BINS (weekly)')
    return row


def new_copy(src, user, *, why: str):
    """A new on-shelf item copied from ``src`` (new SKU; same product, manifest line, order, Price and Retail; checked in
    now), as the register makes for a sold tag."""
    from apps.inventory.models import ItemHistory
    from apps.inventory.services.resale_duplicate import duplicate_item_for_resale

    item = duplicate_item_for_resale(user, src)
    ItemHistory.objects.create(item=item, event_type='note', old_value=src.sku, new_value=item.sku,
                               note=f'New item for THE BINS from {src.sku} ({why})', created_by=user)
    return item


def remove(row, user):
    """Take an item out of THE BINS: the register charges its tag again and it returns to the website."""
    from apps.inventory.models import ItemHistory

    item = row.item
    with transaction.atomic():
        row.delete()
        ItemHistory.objects.create(item=item, event_type='note', old_value='THE BINS', new_value='',
                                   note='Taken out of THE BINS', created_by=user)
    return item


def landing(code: str) -> dict | None:
    """What a phone scan of a bin label shows: the item, today's prices and the week."""
    row = find(code)
    if row is None:
        return None
    item = row.item
    return {
        'title': item.product.title if item.product_id else item.sku,
        'day': DAY_NAMES[today().weekday()],
        'member': f'{day_price(item, member=True):.2f}',
        'non_member': f'{day_price(item, member=False):.2f}',
        'week': ladder(item),
        'sold': item.status == 'sold',
    }


# ── The register ───────────────────────────────────────────────────────────────


def sync_cart(cart) -> None:
    """Called first by ``Cart.recalculate``: every item line whose item is in THE BINS rings at today's bin price
    (member or non-member); a line whose item left the bins goes back to its tag. Never raises."""
    try:
        _sync(cart)
    except Exception:  # pragma: no cover - a failure leaves the lines as they were
        logger.exception('bins sync failed for cart %s', cart.pk)


def is_member(cart) -> bool:
    """A Thrift+ member is on the sale (the card was shown): member bin prices."""
    from apps.thriftplus.models import CartMember

    return CartMember.objects.filter(cart_id=cart.pk).exists()


def _sync(cart) -> None:
    from apps.pos.models import BinItem, CartLine
    from apps.pos.services.sale_mode import apply_sale_to_line

    if cart.status != 'open':
        return
    lines = list(CartLine.objects.filter(cart_id=cart.pk, line_kind=CartLine.LINE_KIND_ITEM, item__isnull=False)
                 .select_related('item').order_by('pk'))
    if not lines:
        return
    in_bins = set(BinItem.objects.filter(item_id__in=[l.item_id for l in lines]).values_list('item_id', flat=True))
    if not in_bins and not any(l.sale_label == CartLine.SALE_LABEL_BINS for l in lines):
        return
    member = is_member(cart)
    day = today()
    for line in lines:
        meta = dict(line.meta or {})
        if line.item_id in in_bins:
            qty = int(line.quantity or 1)
            tag = Decimal(line.unit_price or 0)
            price = day_price(line.item, day, member=member)
            off = ((tag - price) * qty).quantize(CENT)  # below zero when the bin price is over the tag: the line rings higher
            if (line.sale_label, line.sale_percent, line.sale_off, meta.get('bins')) != (
                    CartLine.SALE_LABEL_BINS, ZERO, off, True):
                meta['bins'] = True
                line.meta, line.sale_label, line.sale_percent, line.sale_off = meta, CartLine.SALE_LABEL_BINS, ZERO, off
                line.save()
        elif line.sale_label == CartLine.SALE_LABEL_BINS or meta.get('bins'):
            meta.pop('bins', None)
            line.meta, line.sale_label, line.sale_percent, line.sale_off = meta, '', ZERO, ZERO
            apply_sale_to_line(line)  # the store sale, if one is on; saves the line
