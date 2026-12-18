"""18+ items (owner 2026-12-18, Dash Update #327): one list, ``RestrictedProduct``. Staff mark an item 18+ in
Preprocessing (on the manifest line) or in Processing (check-in, Add item). The mark follows the product, so identical
units get it too. A manifest line with no product yet keeps its mark by order and row number (``RestrictedLine``);
check-in moves it onto the product.

Who reads the list: the register (highlight + "Check ID", ``apps.pos.services.id_check``), THE BINS converter (stops
before the label), the website feeds (18+ products are in none) and the White Elephant converter.
"""
from __future__ import annotations

from apps.thriftplus.models import RestrictedLine, RestrictedProduct


def is_18(product_id) -> bool:
    return bool(product_id) and RestrictedProduct.objects.filter(product_id=product_id).exists()


def products_18(product_ids) -> set[int]:
    ids = {p for p in product_ids if p}
    if not ids:
        return set()
    return set(RestrictedProduct.objects.filter(product_id__in=ids).values_list('product_id', flat=True))


def mark_product(product_id, user=None, *, reason: str = '', sku: str = '') -> bool:
    """Mark a product 18+. True when it was not marked before."""
    from apps.thriftplus.services import members

    _row, made = RestrictedProduct.objects.get_or_create(
        product_id=product_id, defaults={'reason': reason[:120], 'marked_by': user if getattr(user, 'pk', None) else None})
    if made:
        members.log('restricted_marked', actor=user if getattr(user, 'pk', None) else None, product=product_id,
                    **({'sku': sku} if sku else {}))
    return made


def unmark_product(product_id, user=None) -> bool:
    from apps.thriftplus.services import members

    deleted, _ = RestrictedProduct.objects.filter(product_id=product_id).delete()
    if deleted:
        members.log('restricted_unmarked', actor=user if getattr(user, 'pk', None) else None, product=product_id)
    return bool(deleted)


def set_product(product_id, on: bool, user=None, *, reason: str = '', sku: str = '') -> None:
    if on:
        mark_product(product_id, user, reason=reason, sku=sku)
    else:
        unmark_product(product_id, user)


# ── A manifest line (Preprocessing) ────────────────────────────────────────────

def _line_products(order_id: int, row_number: int) -> set[int]:
    """The products this manifest line is known to be: its checked-in items, its Processing rows, and the product
    Preprocessing matched it to ("is")."""
    from apps.inventory.models import Item, ProcessingRow, Product
    from apps.prep_steps.models import PrepLine

    ids = set(Item.objects.filter(purchase_order_id=order_id, manifest_row__row_number=row_number)
              .values_list('product_id', flat=True))
    ids |= set(ProcessingRow.objects.filter(purchase_order_id=order_id, manifest_row__row_number=row_number,
                                            matched_product__isnull=False).values_list('matched_product_id', flat=True))
    matched = set(PrepLine.objects.filter(run__purchase_order_id=order_id, row_number=row_number, match_kind='is',
                                          match_product_id__isnull=False).values_list('match_product_id', flat=True))
    if matched:
        ids |= set(Product.objects.filter(pk__in=matched).values_list('pk', flat=True))
    return {i for i in ids if i}


def line_rows(order_id: int) -> list[int]:
    """The row numbers of an order's 18+ manifest lines: marked on the line, or their product is marked."""
    from apps.inventory.models import Item, ProcessingRow
    from apps.prep_steps.models import PrepLine

    rows = set(RestrictedLine.objects.filter(purchase_order_id=order_id).values_list('row_number', flat=True))
    rows |= set(Item.objects.filter(purchase_order_id=order_id, manifest_row__isnull=False,
                                    product__thrift_restriction__isnull=False)
                .values_list('manifest_row__row_number', flat=True))
    rows |= set(ProcessingRow.objects.filter(purchase_order_id=order_id, manifest_row__isnull=False,
                                             matched_product__thrift_restriction__isnull=False)
                .values_list('manifest_row__row_number', flat=True))
    matched = dict(PrepLine.objects.filter(run__purchase_order_id=order_id, match_kind='is',
                                           match_product_id__isnull=False).values_list('row_number', 'match_product_id'))
    if matched:
        marked = products_18(matched.values())
        rows |= {row for row, product in matched.items() if product in marked}
    return sorted(rows)


def set_line(order_id: int, row_number: int, on: bool, user=None) -> None:
    """Mark (or unmark) a manifest line 18+, and every product the line is already known to be."""
    actor = user if getattr(user, 'pk', None) else None
    if on:
        RestrictedLine.objects.get_or_create(purchase_order_id=order_id, row_number=row_number,
                                             defaults={'marked_by': actor})
    else:
        RestrictedLine.objects.filter(purchase_order_id=order_id, row_number=row_number).delete()
    for product_id in _line_products(order_id, row_number):
        set_product(product_id, on, actor)


def line_is_18(order_id, row_number) -> bool:
    if not order_id or row_number is None:
        return False
    return RestrictedLine.objects.filter(purchase_order_id=order_id, row_number=row_number).exists()


# ── Check-in (Processing) ──────────────────────────────────────────────────────

def at_check_in(product_id, user=None, *, order_id=None, row_number=None, choice=None) -> bool:
    """Called when items are checked in as ``product_id``. ``choice`` is the 18+ switch on the check-in form (True,
    False, or None when the form did not send it). With no choice, a line marked 18+ in Preprocessing marks the
    product. Answers whether the product is 18+ now."""
    if not product_id:
        return False
    actor = user if getattr(user, 'pk', None) else None
    if choice is None:
        if line_is_18(order_id, row_number):
            mark_product(product_id, actor)
        return is_18(product_id)
    set_product(product_id, bool(choice), actor)
    if order_id and row_number is not None:
        if choice:
            RestrictedLine.objects.get_or_create(purchase_order_id=order_id, row_number=row_number,
                                                 defaults={'marked_by': actor})
        else:
            RestrictedLine.objects.filter(purchase_order_id=order_id, row_number=row_number).delete()
    return bool(choice)


def as_choice(value) -> bool | None:
    """The 18+ switch as a request sends it: true / false, or None when it is not there."""
    if value is None or value == '':
        return None
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')
