"""Doing it (owner 2026-12-24, rulebook P12): a new Price or THE BINS, for a row of Needs attention or one scanned item
(Quick reprice > AI choose), and taking it back.

- The product's row is locked first, then the items: two people, or a double click, take turns, and the second one sees
  what the first did. An item never gets two new Prices for one decision.
- A new Price from here stands 30 days, as long as its ThriftBucks grow: AI choose never lowers it before that.
- A new Price writes a ``price_change`` line that says where it came from, and the ThriftBucks start over at once
  (``rewards.reset_many``, P3a). THE BINS only through ``apps/pos/services/bins.py``, with its cap.
- Undo and Switch put back only what still is as it was left here; anything that changed since is left alone.
"""
from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.inventory.models import Item, ItemHistory, Product
from apps.pos.bins_views import _info as bin_info
from apps.pos.bins_views import _item as item_from_scan
from apps.pos.models import BinItem, WrappedGift
from apps.pos.services import bins
from apps.retail.models import Pick
from apps.retail.services import attention, choose
from apps.stocktake.services.counting import label_for
from apps.thriftplus.models import ItemReward, RewardEvent
from apps.thriftplus.services import rewards

BINS, PRICE = Pick.BINS, Pick.PRICE
MAX_UNITS = 2000  # one call; the pages know it too (attentionRow.tsx MOST_UNITS)
STANDS_DAYS = 30  # a new Price from here: until then another scan only prints its label again
LOWEST, HIGHEST = Decimal('0.50'), Decimal('100000')
ATTENTION, SCAN = 'Needs attention', 'AI choose'  # where a move came from: the start of its history line
OURS = tuple(f'{where}: New Price' for where in (ATTENTION, SCAN))
PERSON = 'person'


class RetailError(Exception):
    """Refused, with a code the pages know; nothing changed. ``extra`` goes in the answer beside it."""

    def __init__(self, message: str, code: str, status: int = 400, **extra):
        super().__init__(message)
        self.code, self.status, self.extra = code, status, extra


def clean_price(raw) -> Decimal:
    """A Price a person sent: $0.50 to $100,000."""
    try:
        price = Decimal(str(raw).strip()).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        price = None
    if price is None or not price.is_finite() or not LOWEST <= price <= HIGHEST:
        raise RetailError('A Price is $0.50 to $100,000.', 'BAD_PRICE')
    return price


# ── One item, or many ──────────────────────────────────────────────────────────


def _take_turns(product_ids) -> None:
    """Hold the products until the transaction ends: every move of a product waits here for the one before it."""
    list(Product.objects.select_for_update(no_key=True).filter(pk__in=product_ids).order_by('pk').values_list('pk'))


def _locked(items) -> list[Item]:
    """The items of a queryset, locked, so the register and the other Price pages wait too."""
    return list(items.select_related('product').select_for_update(of=('self',)).order_by('pk'))


def new_price(items: list[Item], price: Decimal, user, why: str) -> None:
    """Put a new Price on locked items. ``why`` is where it came from (``ATTENTION`` or ``SCAN``)."""
    lines = [ItemHistory(item=item, event_type='price_change', old_value=str(item.price), new_value=str(price),
                         note=f'{why}: New Price', created_by=user) for item in items]
    _write_price(items, price)
    rewards.reset_many(items, why=f'{why}: a new Price starts the ThriftBucks over (rulebook P3a)')
    ItemHistory.objects.bulk_create(lines)


def _write_price(items: list[Item], price: Decimal) -> None:
    """Not item.save(): it reads the search words and the order again for each unit, and a row may have over a thousand."""
    Item.objects.filter(pk__in=[i.pk for i in items]).update(price=price, updated_at=timezone.now())
    for item in items:
        item.price = price


def to_bins(items: list[Item], user) -> None:
    """Put locked items in THE BINS, all or none (the caller's transaction)."""
    for item in items:
        try:
            bins.convert(item, user, on_problem='warn')
        except bins.BinError as exc:
            raise RetailError(str(exc), exc.code) from exc
        except IntegrityError as exc:  # put in on THE BINS page this very moment
            raise RetailError(f'{item.sku} is already in THE BINS.', 'ALREADY_IN') from exc


def _moves(items: list[Item]) -> dict[int, ItemHistory]:
    """{item id: its last change of Price}, for the items that got the Price they have here."""
    now = {item.pk: str(item.price) for item in items}
    last = ItemHistory.objects.filter(item_id__in=now, event_type='price_change').order_by('item_id', '-pk').distinct('item_id')
    return {h.item_id: h for h in last if h.note.startswith(OURS) and h.new_value == now[h.item_id]}


def _old_price_back(items: list[Item], moves: dict[int, ItemHistory], old: Decimal, user) -> None:
    """Take a new Price back: the old Price, and the ThriftBucks and their clock as they were."""
    undone = {item.pk: f"{moves[item.pk].note.partition(':')[0]}: undone" for item in items}
    lines = [ItemHistory(item=item, event_type='price_change', old_value=str(item.price), new_value=str(old),
                         note=undone[item.pk], created_by=user) for item in items]
    _write_price(items, old)
    rewards.undo_resets(items, why='New Price undone')
    ItemHistory.objects.bulk_create(lines)


# ── A row of the list ──────────────────────────────────────────────────────────


@transaction.atomic
def act(product_id: int, price: Decimal, action: str, user, new=None) -> dict:
    """Do one row: every unit of the product on the shelf at that Price, also those that do not need attention yet
    (identical units cannot be told apart). THE BINS only when they all fit."""
    gone = RetailError('Someone already did this row.', 'GONE', 409)
    _take_turns([product_id])
    row = {'product_id': product_id, 'price': price}
    units = attention.shelf_units().filter(**row)
    if not attention.flagged().filter(**row).exists():
        raise gone
    count = units.count()
    if action == BINS:
        stock = attention.stock([product_id])[product_id]
        if stock['age_18']:
            raise RetailError('18+ products never go in THE BINS.', bins.AGE_18)
        if count > stock['room']:
            raise RetailError(f"Only {stock['room']} more of these fit in THE BINS." if stock['room'] else
                              'THE BINS are full for this product.', 'BINS_ROOM', room=stock['room'])
    if count > MAX_UNITS:
        raise RetailError(f'{count:,} units here. At most {MAX_UNITS:,} at a time.', 'TOO_MANY')
    items = _locked(units)
    if not items:  # the last one sold this very moment
        raise gone
    if action == BINS:
        to_bins(items, user)
        new = None
    else:
        new = clean_price(new) if new is not None else choose.pick_for(items[0], live=False).new_price
        if new is None:
            raise RetailError('No lower Price is possible.', 'NO_LOWER')
        if new == price:
            raise RetailError('That is its Price already.', 'BAD_PRICE')
        new_price(items, new, user, ATTENTION)
    return {
        'action': action, 'done': len(items), 'old_price': f'{price:.2f}', 'new_price': f'{new:.2f}' if new else None,
        'item_ids': [i.pk for i in items],
        'labels': [label_for(i) for i in items] if action == PRICE else [],
        'bin_tags': [bins.tag_data(i) for i in items] if action == BINS else [],
    }


@transaction.atomic
def undo(action: str, item_ids: list[int], old_price: Decimal, user) -> dict:
    """Put items back: the old Price and its ThriftBucks, or out of THE BINS. One that was sold or changed since is left
    alone and counted in ``skipped``."""
    ids = set(item_ids)
    if len(ids) > MAX_UNITS:
        raise RetailError(f'At most {MAX_UNITS:,} at a time.', 'TOO_MANY')
    _take_turns(Item.objects.filter(pk__in=ids).values_list('product_id', flat=True))
    items = [i for i in _locked(Item.objects.filter(pk__in=ids)) if i.status in attention.ACTIVE]
    in_bins = {b.item_id: b for b in BinItem.objects.filter(item__in=items)}
    done = 0
    if action == BINS:
        for item in items:
            if item.pk in in_bins and item.price == old_price:
                in_bins[item.pk].item = item
                bins.remove(in_bins[item.pk], user)
                done += 1
    else:
        moves = _moves([i for i in items if i.pk not in in_bins])
        back = [i for i in items if i.pk in moves and Decimal(moves[i.pk].old_value) == old_price]
        _old_price_back(back, moves, old_price, user)
        done = len(back)
    return {'undone': done, 'skipped': len(ids) - done}


# ── One scanned item ───────────────────────────────────────────────────────────


def _find(raw) -> Item:
    item = item_from_scan(raw)
    if item is None:
        raise RetailError('No item with that code.', 'NOT_FOUND', 404)
    return item


def _check(item: Item) -> None:
    """Refuse an item there is nothing to choose for."""
    if item.status == 'sold':
        raise RetailError(f'{item.sku} is marked sold.', 'ITEM_SOLD')
    if item.status not in attention.ACTIVE:
        raise RetailError(f'{item.sku} is marked {item.get_status_display().lower()}.', 'NOT_ACTIVE')
    if BinItem.objects.filter(item=item).exists():
        raise RetailError(f'{item.sku} is already in THE BINS.', 'ALREADY_IN', bin=bin_info(item))
    if WrappedGift.objects.filter(item=item).exists():  # its Price is the gift's until it is unwrapped
        raise RetailError(f'{item.sku} is a White Elephant gift. Unwrap it first.', 'ITEM_WRAPPED')
    if not item.price or item.price <= 0:
        raise RetailError(f'{item.sku} has no Price.', 'NO_PRICE')


def _no_bins(item: Item) -> str:
    """Why THE BINS cannot take an item now, or ''."""
    if item.source == 'consignment':
        return 'Consignment never goes in THE BINS'
    stock = attention.stock([item.product_id])[item.product_id]
    return '18+ never goes in THE BINS' if stock['age_18'] else '' if stock['room'] else 'THE BINS are full'


def _move_of(item: Item, days: int) -> tuple[ItemHistory, int] | None:
    """(the new Price the item got here less than ``days`` ago, how many days ago), when it still has it."""
    move = _moves([item]).get(item.pk)
    ago = (timezone.localdate() - timezone.localdate(move.created_at)).days if move else days
    return (move, ago) if ago < days else None


def _answer(item: Item, action: str, *, old: Decimal, why: str, source: str, flagged: bool, days: int | None,
            lower: Decimal | None = None, repeat: bool = False) -> dict:
    """What the page shows and prints. ``lower`` is the new Price it could still switch to from THE BINS; ``repeat``:
    nothing was done now, it is the answer from before."""
    if action == BINS:
        blocked = '' if lower else 'No lower Price'
        other = {'action': PRICE, 'new_price': f'{lower:.2f}'} if lower else None
    else:
        blocked = _no_bins(item)
        other = None if blocked else {'action': BINS, 'new_price': None}
    brand = (item.product.brand or '').strip()
    return {
        'item_id': item.pk, 'sku': item.sku, 'title': item.product.title, 'brand': '' if brand.lower() == 'generic' else brand,
        'retail': f'{item.retail:.2f}' if (item.retail or 0) > 0 else None,
        'action': action, 'repeat': repeat, 'why': why, 'source': source, 'old_price': f'{old:.2f}', 'new_price': f'{item.price:.2f}',
        'flagged': flagged, 'days': days,
        'more': attention.shelf_units().filter(product_id=item.product_id, price=old).exclude(pk=item.pk).count(),
        'label': label_for(item) if action == PRICE else None, 'bin': bin_info(item) if action == BINS else None,
        'other': other, 'other_blocked': blocked,
    }


def _same_again(item: Item) -> dict | None:
    """The answer once more for an item whose new Price from here still stands: another scan prints its label again and
    never lowers it twice."""
    found = _move_of(item, STANDS_DAYS)
    if found is None:
        return None
    move, ago = found
    old = Decimal(move.old_value)
    pick = Pick.objects.filter(product_id=item.product_id, price=old, new_price=item.price).first()
    why = f"New Price {ago} day{'' if ago == 1 else 's'} ago" if ago else pick.why if pick else ''
    flagged, days = False, None
    # How it stood at the old Price is on the reset that came with the new one.
    reset = (RewardEvent.objects.filter(item_reward_id=item.pk, run__isnull=True, reason='markdown_reset',
                                        on=timezone.localdate(move.created_at))
             .select_related('item_reward').order_by('-pk').first())
    if reset and (before := (reset.detail or {}).get('before')):
        since = date.fromisoformat(before['reset_on']) if before['reset_on'] else reset.item_reward.floor_date
        flagged = before['status'] == ItemReward.STATUS_CAPPED
        days = (reset.on - max(since, reset.item_reward.floor_date)).days
    return _answer(item, PRICE, old=old, why=why, source=pick.source if pick else PERSON, flagged=flagged, days=days, repeat=True)


def _do(item: Item, pick: Pick, to: str | None, new: Decimal | None, user) -> dict:
    """Do it to a locked item. ``to``: what the person decided; without it the pick decides."""
    old, flagged = item.price, attention.flagged().filter(pk=item.pk).exists()
    days, lower = attention.days_at_price(item), pick.new_price
    if to:
        action, why, source = to, choose.fact_line(pick.facts), PERSON
    else:
        action, why, source = pick.action, pick.why, pick.source
        blocked = _no_bins(item)
        if action == BINS and blocked:
            action, why = PRICE, blocked
        elif action == PRICE and lower is None and not blocked:
            action = BINS
    if action == BINS:
        to_bins([item], user)
    else:
        price = new or lower
        if price is None:
            raise RetailError(f'{item.sku}: no lower Price is possible.', 'NO_LOWER')
        if price == old:
            raise RetailError('That is its Price already.', 'BAD_PRICE')
        new_price([item], price, user, SCAN)
    return _answer(item, action, old=old, why=why, source=source, flagged=flagged, days=days, lower=lower)


def choose_item(raw, user, *, to: str | None = None, new=None) -> dict:
    """Choose for a scanned item and do it. The AI is asked before anything is locked: it may take seconds."""
    item = _find(raw)
    _check(item)
    new = clean_price(new) if new is not None else None
    to = to or (PRICE if new else None)
    repeat = to != BINS and new is None
    if repeat and (again := _same_again(item)):
        return again
    pick, seen = choose.pick_for(item, live=repeat), item.price
    with transaction.atomic():
        _take_turns([item.product_id])
        item = _locked(Item.objects.filter(pk=item.pk))[0]
        _check(item)
        if repeat and (again := _same_again(item)):  # scanned twice at the same moment
            return again
        if item.price != seen:
            raise RetailError(f'{item.sku} got another Price just now. Scan it again.', 'GONE', 409)
        return _do(item, pick, to, new, user)


@transaction.atomic
def switch(raw, user, to: str, new=None) -> dict:
    """The other choice for an item just done: it is put back as it was, then ``to`` is done to it."""
    item = _find(raw)
    new = clean_price(new) if new is not None else None
    _take_turns([item.product_id])
    item = _locked(Item.objects.filter(pk=item.pk))[0]
    row = BinItem.objects.filter(item=item).first()
    if to == PRICE and row is None and new is None and (again := _same_again(item)):
        return again  # it has it already
    if to == PRICE and row is not None and item.status != 'sold':
        row.item = item
        bins.remove(row, user)
    elif row is None and item.status in attention.ACTIVE and (found := _move_of(item, 1)):  # just done: today
        _old_price_back([item], {item.pk: found[0]}, Decimal(found[0].old_value), user)
    _check(item)
    return _do(item, choose.pick_for(item, live=False), to, new, user)
