"""White Elephant gifts (Dash Update #285, owner 2026-12-11) and any later special with a printed tag.

- **Generic tag:** a ``SpecialItem`` with a ``code`` (WE-K10). Its tag's QR is ``HTTPS://ECOTHRIFT.US/I/WE-K10``; the
  register rings the row at its price, like the Pink tag button did (the line counts toward the row's order).
- **Convert:** one item wrapped as a gift (``WrappedGift``). It takes the special's price and comes off the website; its
  tag's QR is ``WE-<SKU>``. The register sells the item itself through that tag (so it is marked sold then, and its order
  gets the sale), with the special's name on the sale and the receipt, never the item's title.
- A phone that scans either tag lands on a festive page that names the type and price only (``core.views.i_link``).
"""
from __future__ import annotations

from django.db import transaction

from apps.inventory.services.scan_code import tag_link

PREFIX = 'WE-'


class SpecialError(Exception):
    def __init__(self, message: str, code: str):
        super().__init__(message)
        self.code = code


def is_special_code(code: str) -> bool:
    return (code or '').strip().upper().startswith(PREFIX)


def tag_data(special, qr_code: str) -> dict:
    """What the print server's ``white_elephant`` tag draws."""
    return {
        'band': special.tag_band or 'WHITE ELEPHANT',
        'type': special.tag_type,
        'price': f'{special.price:.2f}',
        'qr': tag_link(qr_code),
        'cheeky': special.tag_cheeky,
    }


def gift_code(item) -> str:
    return f'{PREFIX}{item.sku.upper()}'


def find(code: str):
    """A scanned WE- code: ``('special', SpecialItem)``, ``('gift', WrappedGift)`` or ``(None, None)``."""
    from apps.pos.models import SpecialItem, WrappedGift

    code = (code or '').strip().upper()
    if not code.startswith(PREFIX):
        return None, None
    special = SpecialItem.objects.filter(code__iexact=code, active=True).select_related('purchase_order').first()
    if special is not None:
        return 'special', special
    gift = (WrappedGift.objects.select_related('item__product', 'special')
            .filter(item__sku__iexact=code[len(PREFIX):]).first())
    return ('gift', gift) if gift is not None else (None, None)


def convert(item, special, user):
    """Wrap ``item`` as ``special``: its price becomes the special's, it leaves the website (storefront skips wrapped
    items), and it stays unsold until the register sells it through the new tag."""
    from apps.inventory.models import ItemHistory
    from apps.pos.models import WrappedGift
    from apps.thriftplus.services.register import is_restricted

    if not special.code or not special.active:
        raise SpecialError('Pick a White Elephant type and price.', 'SPECIAL_NOT_TAGGED')
    # A "sold" status is often wrong while the piece is in hand (owner 11-24); the register moves that old sale aside
    # when the gift's tag is scanned, as it does for any sold tag.
    if item.source == 'consignment':
        raise SpecialError(f'{item.sku} is a consignment item; it cannot be wrapped.', 'ITEM_CONSIGNMENT')
    if not special.tag_cheeky and is_restricted(item):
        raise SpecialError(f'{item.sku} is 18+. Only the X-White Elephant can hold it.', 'ITEM_18_PLUS')
    with transaction.atomic():
        gift = WrappedGift.objects.select_for_update().filter(item=item).first()
        if gift is None:
            gift = WrappedGift(item=item, special=special, old_price=item.price, created_by=user)
        else:
            gift.special = special
        gift.save()
        if item.price != special.price:
            ItemHistory.objects.create(item=item, event_type='price_change', old_value=str(item.price),
                                       new_value=str(special.price), note=f'Wrapped as {special.name}',
                                       created_by=user)
            item.price = special.price
            item.save(update_fields=['price', 'updated_at'])
    return gift


def undo(gift, user):
    """Unwrap: the item gets its old price back and returns to the website."""
    from apps.inventory.models import ItemHistory

    item = gift.item
    with transaction.atomic():
        if item.status != 'sold' and item.price != gift.old_price:
            ItemHistory.objects.create(item=item, event_type='price_change', old_value=str(item.price),
                                       new_value=str(gift.old_price), note=f'Unwrapped from {gift.special.name}',
                                       created_by=user)
            item.price = gift.old_price
            item.save(update_fields=['price', 'updated_at'])
        gift.delete()
    return item


def landing(code: str) -> dict | None:
    """What the phone page for a scanned WE- tag shows: the heading, the type and the price, nothing else."""
    kind, row = find(code)
    if kind is None:
        return None
    special = row if kind == 'special' else row.special
    return {'band': special.tag_band or 'WHITE ELEPHANT', 'type': special.tag_type,
            'price': f'{special.price:.2f}'.removesuffix('.00'), 'adult': special.tag_cheeky}
