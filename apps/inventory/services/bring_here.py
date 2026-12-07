"""Bring here: find a scanned item on any order and bring its Added line to the order being processed (Dash Update #252,
Bill 2026-12-07: an item checked in on the wrong order, like MISFIT, needs a quick fix from the right order's page).

The scan box decides first: our SKUs are ``ITM`` + digits, so a SKU scan skips the order's text search and comes here.
One exact lookup on the unique SKU, then the direct links (item -> check-in -> line -> order): a few milliseconds at any
size, never a scan of other orders. The lines to join are this order's only (about a thousand at most).

The move itself is ``move_added_line.move`` (#240), with ``join_row_id`` when the goods join a manifest line here.
"""
from __future__ import annotations

import re
from typing import Any

from django.db.models import Q

from apps.inventory.models import Item, ProcessingRow, PurchaseOrder
from apps.inventory.services import move_added_line

SKU_RE = re.compile(r'^ITM\d+$')
LINES_LIMIT = 8


def find_item(raw: str) -> Item | None:
    """Exact SKU match. Upper case first (every SKU we print); an old tag as typed after. Both use the unique index."""
    text = str(raw or '').strip()
    if not text:
        return None
    rel = ('purchase_order', 'product', 'check_in__processing_row')
    item = Item.objects.select_related(*rel).filter(sku=text.upper()).first()
    if item is None and text != text.upper():
        item = Item.objects.select_related(*rel).filter(sku=text).first()
    return item


def line_of(item: Item) -> ProcessingRow | None:
    """The Processing line the item is on: its check-in's line, else its manifest line's, else a line listing it."""
    if item.check_in_id and item.check_in.processing_row_id:
        return item.check_in.processing_row
    on_order = ProcessingRow.objects.filter(purchase_order_id=item.purchase_order_id)
    if item.manifest_row_id:
        return on_order.filter(manifest_row_id=item.manifest_row_id).order_by('split_seq', 'row_number').first()
    return on_order.filter(item_ids__contains=[item.pk]).order_by('row_number').first()


def _line_out(row: ProcessingRow) -> dict[str, Any]:
    return {
        'processing_row_id': row.pk,
        'row_number': row.row_number,
        'row_kind': row.row_kind,
        'title': row.title,
        'quantity': row.quantity,
        'checked_in': row.qty_dispositioned,
    }


def _why_not(order: PurchaseOrder, item: Item, line: ProcessingRow | None) -> str:
    """Why this item's line cannot come here; empty when it can."""
    there = item.purchase_order.order_number if item.purchase_order_id else 'no order'
    if not item.purchase_order_id:
        return 'It is on no order.'
    if line is None:
        return f'It is on {there} but on no line there.'
    if line.row_kind != ProcessingRow.ROW_KIND_ADDED:
        return f'It is on manifest line {line.row_number} of {there}. Only Added lines can be brought over.'
    for o, side in ((item.purchase_order, 'its lines stay on it'), (order, 'nothing can come onto it')):
        word = move_added_line.closed_word(o)
        if word:
            return f'{o.order_number} is {word}, so {side}.'
    if order.finalized_at is None:
        return f'{order.order_number} has no Processing queue yet (its prep is not finished).'
    return ''


def manifest_lines(order: PurchaseOrder, *, product_id: int | None, search: str = '') -> list[dict[str, Any]]:
    """This order's manifest lines to join. Typed words: lines whose text has them all. Nothing typed: the lines with
    the item's product attached (the likely ones)."""
    qs = ProcessingRow.objects.filter(
        purchase_order=order, row_kind=ProcessingRow.ROW_KIND_MANIFEST, manifest_row__isnull=False,
    )
    words = str(search or '').split()[:5]
    if words:
        for w in words:
            qs = qs.filter(Q(search_string__icontains=w) | Q(title__icontains=w))
    elif product_id:
        qs = qs.filter(Q(matched_product_id=product_id) | Q(product_links__has_key=str(product_id)))
    else:
        return []
    return [_line_out(r) for r in qs.order_by('row_number')[:LINES_LIMIT]]


def locate(order: PurchaseOrder, sku: str, search: str = '') -> dict[str, Any]:
    """Where the scanned item is, whether its line can come to ``order``, and this order's lines it could join."""
    item = find_item(sku)
    if item is None:
        return {'found': False, 'sku': str(sku or '').strip().upper()}
    line = line_of(item)
    same = item.purchase_order_id == order.pk
    blocked = '' if same else _why_not(order, item, line)
    return {
        'found': True,
        'sku': item.sku,
        'item': {
            'id': item.pk,
            'title': item.product.title if item.product_id else '',
            'price': str(item.price) if item.price is not None else None,
            'status': item.status,
        },
        'order': {'id': item.purchase_order_id, 'order_number': item.purchase_order.order_number if item.purchase_order_id else ''},
        'same_order': same,
        'line': _line_out(line) if line else None,
        'bring_blocked': blocked,
        'lines': [] if same or blocked else manifest_lines(order, product_id=item.product_id, search=search),
    }


def bring(user, order: PurchaseOrder, sku: str, join_row_id: Any = None) -> dict[str, Any]:
    """Bring the scanned item's Added line (its check-ins and items) to ``order``; onto a manifest line when one is picked."""
    item = find_item(sku)
    if item is None:
        raise move_added_line.MoveLineError(f'No item has the SKU {str(sku or "").strip().upper()}.')
    if item.purchase_order_id == order.pk:
        raise move_added_line.MoveLineError(f'{item.sku} is already on {order.order_number}.')
    line = line_of(item)
    blocked = _why_not(order, item, line)
    if blocked:
        raise move_added_line.MoveLineError(blocked)
    root_id = line.split_parent_id or line.pk
    return move_added_line.move(user, item.purchase_order, root_id, order.pk, join_row_id=join_row_id)
