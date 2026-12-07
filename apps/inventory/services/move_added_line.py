"""Move an Added line to another order (Dash Update #240, Bill 2026-11-30: "Allow my processors to move a added
manifest line and its associated checkins to a diff order").

Two trucks are processed side by side, so goods get added to the wrong one. In one transaction:

- the line goes to the other order, after that order's last line (sub rows split off it go along);
- its check-ins go with it, and their Restoration jobs, which keep their own copy of the order;
- its items go with it, and so do items made from them that have no check-in of their own (a sold tag's twin, a copy
  for resale). Each item's cost is figured again by the other order's own rule (``PurchaseOrder.compute_item_cost`` on
  the item's retail). SKUs, tags, prices, statuses and shelf locations never change, so nothing is reprinted;
- a pallet of the truck they leave is not on the other truck, so it comes off the check-ins, the items and their bad-tag
  traces; a trace's order follows its item.

Moving it back is the same action (the pallets come back too). The record: an entry in the line's own list
(``ProcessingRow.transforms``, op ``move_order``: who, when, from and to) and a note in each item's history (the Item
window shows it).

Bring here (Dash Update #252): the same move started from the order the goods belong to, and it may land on one of that
order's manifest lines instead of as an Added line (``join_row_id``). Then the check-ins and items become that manifest
line's, the Added line is removed, and the manifest line keeps the record (op ``join_added_line``: the Added line's
title, numbers, check-ins and items). A Misfit item brought to a real truck becomes a purchased item, and back.
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.db.models import Max, Q
from django.utils import timezone

from apps.inventory.models import (
    Item, ItemCheckIn, ItemHistory, ProcessingRow, PurchaseOrder, RestorationJob, TruckPallet,
)
from apps.inventory.services.processing_workspace import (
    _processing_row_item_ids,
    build_workspace_patch,
    refresh_processing_rows_denorm,
)

RECENT_DAYS = 7          # an order with a check-in this recently is being processed now
SEARCH_LIMIT = 25
OP_MOVE_ORDER = 'move_order'
HISTORY_NOTE = 'Line moved to another order in Processing'
OP_JOIN_ADDED_LINE = 'join_added_line'
_COPY_MARK = 'DUPLICATE_FOR_RESALE_FROM:'          # services/resale_duplicate.py
_COPY_OF = re.compile(re.escape(_COPY_MARK) + r'(\S+)')


class MoveLineError(ValueError):
    """Plain words for the person."""


# --- which orders -------------------------------------------------------------------------------------------------


def closed_word(order: PurchaseOrder) -> str:
    """Why nothing moves on or off this order; empty while it is open."""
    from apps.inventory.services.misfit import is_misfit_order

    if is_misfit_order(order):
        # A holding order, made "complete" (no real purchase): its lines always move off to the truck they belong to
        # (#252). Nothing moves onto it here: it has no Processing queue.
        return ''
    if order.truck_finalized_at or order.closeout_status == 'finalized':
        return 'finalized'
    if order.status == 'complete' or order.closed_at:
        return 'closed'
    if order.status == 'cancelled':
        return 'cancelled'
    return ''


def open_orders():
    """Orders a line can go to: open (``closed_word``), with a Processing queue.

    A truck still in prep has no queue: its lines take their manifest numbers when prep is finished, and a line already
    sitting on one of those numbers would stop it.
    """
    return (
        PurchaseOrder.objects.filter(truck_finalized_at__isnull=True, closed_at__isnull=True, finalized_at__isnull=False)
        .exclude(closeout_status='finalized')
        .exclude(status__in=('complete', 'cancelled'))
    )


def _order_out(order: PurchaseOrder) -> dict[str, Any]:
    return {
        'id': order.pk,
        'order_number': order.order_number,
        'vendor': order.vendor_name_cache or (order.vendor.name if order.vendor_id else ''),
    }


def choices(order: PurchaseOrder, processing_row_id: int, search: str = '') -> dict[str, Any]:
    """The window's orders: the ones being processed now, newest check-in first; with a search, any open order by number."""
    _check_line(order, ProcessingRow.objects.filter(pk=processing_row_id).first())
    word = closed_word(order)
    if word:
        return {'blocked': f'{order.order_number} is {word}, so its lines stay on it.', 'orders': []}
    qs = open_orders().exclude(pk=order.pk).select_related('vendor')
    words = str(search or '').split()[:5]
    if words:
        for w in words:
            qs = qs.filter(order_number__icontains=w)
        found = list(qs.order_by('-ordered_date', '-id')[:SEARCH_LIMIT])
    else:
        since = timezone.now() - timedelta(days=RECENT_DAYS)
        last = dict(
            ItemCheckIn.objects.filter(created_at__gte=since).order_by()
            .values('purchase_order_id').annotate(last=Max('created_at')).values_list('purchase_order_id', 'last')
        )
        found = sorted(qs.filter(pk__in=last), key=lambda po: last[po.pk], reverse=True)
    return {'blocked': '', 'orders': [_order_out(po) for po in found]}


# --- the move -----------------------------------------------------------------------------------------------------


def _check_line(order: PurchaseOrder, row: ProcessingRow | None) -> None:
    if row is None:
        raise MoveLineError('That line is gone.')
    if row.purchase_order_id != order.pk:
        # Someone else moved it first (two people pressing at once).
        raise MoveLineError(f'This line is already on {row.purchase_order.order_number}, line {row.row_number}.')
    if row.row_kind != ProcessingRow.ROW_KIND_ADDED:
        raise MoveLineError(f'Line {row.row_number} is on the manifest. Only Added lines can be moved.')


def _locked_line(processing_row_id: int) -> list[ProcessingRow]:
    """The line and the sub rows split off it, locked. Check-ins first, then lines: Edit and Undo check-in lock that way."""
    root_id = (
        ProcessingRow.objects.filter(pk=processing_row_id).values_list('split_parent_id', flat=True).first()
        or processing_row_id
    )
    family = Q(pk=root_id) | Q(split_parent_id=root_id)
    ids = list(ProcessingRow.objects.filter(family).values_list('pk', flat=True))
    list(ItemCheckIn.objects.select_for_update().filter(processing_row_id__in=ids).order_by('pk').values_list('pk'))
    return list(ProcessingRow.objects.select_for_update().filter(family).order_by('pk'))


def _made_from(items: list[Item], order: PurchaseOrder) -> list[Item]:
    """Items of this order with no check-in of their own that were made from these: a sold tag's twin (``parent_item``)
    and copies for resale (their notes name the SKU). They came off the same truck."""
    loose = list(
        Item.objects.filter(purchase_order=order, check_in__isnull=True, manifest_row__isnull=True)
        .filter(Q(parent_item__isnull=False) | Q(notes__contains=_COPY_MARK))
        .values_list('pk', 'sku', 'parent_item_id', 'notes')
    )
    ids, skus = {i.pk for i in items}, {i.sku for i in items}
    made: set[int] = set()
    while True:
        new = [
            (pk, sku) for pk, sku, parent_id, notes in loose
            if pk not in ids and (parent_id in ids or skus & set(_COPY_OF.findall(notes or '')))
        ]
        if not new:
            break
        for pk, sku in new:
            ids.add(pk)
            made.add(pk)
            skus.add(sku)
    return list(Item.objects.select_for_update().filter(pk__in=made).order_by('pk')) if made else []


def _pallets_there(rows: list[ProcessingRow], order: PurchaseOrder) -> dict[int, list[int]]:
    """Pallet -> check-ins, for a line going back to a truck it left: the pallets it was checked in from there."""
    of_check_in: dict[int, int] = {}
    for r in rows:
        for entry in r.transforms or []:
            if entry.get('op') == OP_MOVE_ORDER and entry.get('from_order_id') == order.pk:
                of_check_in.update({int(k): v for k, v in (entry.get('pallets') or {}).items()})
    still = set(TruckPallet.objects.filter(purchase_order=order, pk__in=of_check_in.values()).values_list('pk', flat=True))
    out: dict[int, list[int]] = defaultdict(list)
    for check_in_id, pallet_id in of_check_in.items():
        if pallet_id in still:
            out[pallet_id].append(check_in_id)
    return out


def _join_target(to_order: PurchaseOrder, join_row_id: Any) -> ProcessingRow | None:
    """The manifest line of the other order the goods join (Bring here, #252), locked; None = they stay an Added line."""
    if join_row_id in (None, '', 0, '0'):
        return None
    try:
        jid = int(str(join_row_id).strip())
    except (TypeError, ValueError):
        raise MoveLineError('Pick a manifest line.') from None
    target = ProcessingRow.objects.select_for_update().filter(pk=jid).first()
    if target is None or target.purchase_order_id != to_order.pk:
        raise MoveLineError(f'That line is not on {to_order.order_number}. Pick another one.')
    if target.row_kind != ProcessingRow.ROW_KIND_MANIFEST or not target.manifest_row_id:
        raise MoveLineError(f'Line {target.row_number} is not a manifest line. Pick a manifest line or Add line.')
    return target


def _source_for(order: PurchaseOrder, current: str) -> str:
    """A Misfit order's items are Misfit items; a real truck's are purchased (processing_ops check-in rule)."""
    from apps.inventory.services.misfit import is_misfit_order

    if current not in ('misfit', 'purchased'):
        return current
    return 'misfit' if is_misfit_order(order) else 'purchased'


def move(
    user, order: PurchaseOrder, processing_row_id: int, to_order_id: Any, join_row_id: Any = None,
) -> dict[str, Any]:
    """Move the Added line, its check-ins and its items to the other order; with ``join_row_id``, onto that manifest
    line of it (Bring here, #252). Raises MoveLineError with plain words."""
    from apps.inventory.processing_ops import _next_processing_row_number
    from apps.inventory.services.processing_workspace import merge_product_links_for_rows
    from apps.stocktake.models import BadTag

    try:
        to_id = int(str(to_order_id).strip())
    except (TypeError, ValueError):
        raise MoveLineError('Pick an order.') from None
    with transaction.atomic():
        rows = _locked_line(processing_row_id)
        row = next((r for r in rows if r.pk == processing_row_id), None)
        _check_line(order, row)
        # Both orders, always in the same sequence, so two moves the opposite way cannot wait on each other. A check-in
        # on either order is not held up (no_key), closing the truck is.
        orders = {
            po.pk: po
            for po in PurchaseOrder.objects.select_for_update(no_key=True).filter(pk__in={order.pk, to_id}).order_by('pk')
        }
        from_order, to_order = orders[order.pk], orders.get(to_id)
        if to_order is None:
            raise MoveLineError('That order is gone. Pick another one.')
        if to_order.pk == from_order.pk:
            raise MoveLineError(f'This line is already on {from_order.order_number}.')
        if closed_word(from_order):
            raise MoveLineError(f'{from_order.order_number} is {closed_word(from_order)}, so its lines stay on it.')
        if closed_word(to_order):
            raise MoveLineError(f'{to_order.order_number} is {closed_word(to_order)}. Pick an open order.')
        if to_order.finalized_at is None:
            raise MoveLineError(f'{to_order.order_number} has no Processing queue yet (its prep is not finished).')
        target = _join_target(to_order, join_row_id)

        row_ids = [r.pk for r in rows]
        check_ins = list(ItemCheckIn.objects.filter(processing_row_id__in=row_ids, purchase_order=from_order).order_by('pk'))
        row_of_check_in = {c.pk: c.processing_row_id for c in check_ins}
        pallets_there = _pallets_there(rows, to_order)
        listed = {i for r in rows for i in _processing_row_item_ids(r)}
        items = list(
            Item.objects.select_for_update()
            .filter(Q(check_in_id__in=row_of_check_in) | Q(pk__in=listed, check_in__isnull=True), purchase_order=from_order)
            .order_by('pk')
        )
        items += _made_from(items, from_order)
        if any(i.manifest_row_id for i in items):
            raise MoveLineError('Some of its items belong to a manifest line of this order, so it cannot be moved.')
        item_ids = [i.pk for i in items]

        now = timezone.now()
        number = _next_processing_row_number(to_order)
        was: dict[int, str] = {}
        from_numbers: dict[int, int] = {}
        became: dict[int, str] = {}
        for r in sorted(rows, key=lambda x: (x.split_parent_id is not None, x.row_number)):
            from_number = r.row_number
            from_numbers[r.pk] = from_number
            was[r.pk] = f'{from_order.order_number} line {from_number}'
            became[r.pk] = f'{to_order.order_number} line {target.row_number if target else number}'
            r.purchase_order = to_order
            r.row_number = number
            r.transforms = [*(r.transforms or []), {
                'op': OP_MOVE_ORDER,
                'from_order_id': from_order.pk,
                'from_order_number': from_order.order_number,
                'from_row_number': from_number,
                'to_order_id': to_order.pk,
                'to_order_number': to_order.order_number,
                'to_row_number': number,
                'check_ins': sum(1 for c in check_ins if c.processing_row_id == r.pk),
                'pallets': {str(c.pk): c.pallet_id for c in check_ins if c.processing_row_id == r.pk and c.pallet_id},
                'by': getattr(user, 'pk', None),
                'at': now.isoformat(),
            }]
            r.save(update_fields=['purchase_order', 'row_number', 'transforms', 'updated_at'])
            number += 1

        ItemCheckIn.objects.filter(pk__in=row_of_check_in).update(purchase_order=to_order, pallet=None, updated_at=now)
        RestorationJob.objects.filter(item_check_in_id__in=row_of_check_in).update(purchase_order=to_order)
        by_retail: dict[Any, list[int]] = defaultdict(list)
        for item in items:
            by_retail[(item.retail, _source_for(to_order, item.source))].append(item.pk)
        for (retail, source), ids in by_retail.items():
            # Plain updates: Item.save() would figure every other item of both orders again, unchanged.
            Item.objects.filter(pk__in=ids).update(
                purchase_order=to_order, pallet=None, cost=to_order.compute_item_cost(retail), source=source,
                updated_at=now,
            )
        BadTag.objects.filter(item_id__in=item_ids, purchase_order=from_order).update(purchase_order=to_order, pallet=None)
        for pallet_id, ids in pallets_there.items():
            ids = [i for i in ids if i in row_of_check_in]
            ItemCheckIn.objects.filter(pk__in=ids).update(pallet_id=pallet_id)
            Item.objects.filter(check_in_id__in=ids).update(pallet_id=pallet_id)
            BadTag.objects.filter(item__check_in_id__in=ids, purchase_order=to_order).update(pallet_id=pallet_id)
        ItemHistory.objects.bulk_create([
            ItemHistory(
                item=item,
                event_type='note',
                old_value=was[row_of_check_in.get(item.check_in_id, row.pk)],
                new_value=became[row_of_check_in.get(item.check_in_id, row.pk)],
                note=HISTORY_NOTE,
                created_by=user,
            )
            for item in items
        ], batch_size=500)
        if target is not None:
            # Onto the manifest line: its check-ins and items now, the Added line goes (#252).
            ItemCheckIn.objects.filter(pk__in=row_of_check_in).update(
                processing_row=target, manifest_row_id=target.manifest_row_id,
                origin=ItemCheckIn.ORIGIN_PROCESSING, updated_at=now,
            )
            Item.objects.filter(pk__in=item_ids).update(manifest_row_id=target.manifest_row_id, updated_at=now)
            target.product_links = merge_product_links_for_rows(target, *rows)
            target.transforms = [*(target.transforms or []), {
                'op': OP_JOIN_ADDED_LINE,
                'from_order_id': from_order.pk,
                'from_order_number': from_order.order_number,
                'added_rows': [
                    {'id': r.pk, 'title': r.title, 'from_row_number': from_numbers[r.pk],
                     'quantity': r.quantity}
                    for r in rows
                ],
                'check_ins': sorted(row_of_check_in),
                'items': sorted(item_ids),
                'by': getattr(user, 'pk', None),
                'at': now.isoformat(),
            }]
            target.save(update_fields=['product_links', 'transforms', 'updated_at'])
            ProcessingRow.objects.filter(pk__in=row_ids).delete()
            refresh_processing_rows_denorm(to_order, processing_row_ids=[target.pk])
        else:
            refresh_processing_rows_denorm(to_order, processing_row_ids=row_ids)

    moved = target or next(r for r in rows if r.pk == processing_row_id)
    return {
        'processing_row_id': moved.pk,
        'joined': target is not None,
        'moved_processing_row_ids': row_ids,
        'from_order': {'id': from_order.pk, 'order_number': from_order.order_number},
        'to_order': {'id': to_order.pk, 'order_number': to_order.order_number},
        'row_number': moved.row_number,
        'check_ins': len(row_of_check_in),
        'items': len(item_ids),
        'workspace_patch': build_workspace_patch(from_order, touched_processing_row_ids=[]),
    }
