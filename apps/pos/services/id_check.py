"""18+ items at the register (owner 2026-12-18, Dash Update #327): "when they pull up in register they need to have a
flag or highlight on the line and at payment you need to check id (or check id when rung up... like alcohol)".

- An 18+ line is an item line whose product is on the 18+ list (``thriftplus.RestrictedProduct``).
- Built but OFF, waiting for the owner (Mainline 12-18): an X-rated White Elephant line (``SpecialItem.tag_cheeky``; its
  tag prints "ADULTS 18+" and no item is behind it) also counts when the AppSetting ``pos.id_check_x_white_elephant`` is
  true. Off by default: that special sells about 100 times on a Saturday, so an ID tap on each is his call.
- "Check ID" comes up when the item is rung, once per sale. One tap says the ID was checked; payment waits for it.
- Every register, member or not, Thrift+ on or off (rulebook J7: "ID every time").
- Nothing from the ID is kept: only who tapped and when, on the sale (rulebook J3).
"""
from __future__ import annotations

from django.utils import timezone

NEEDED_CODE = 'ID_CHECK_NEEDED'
# A register screen opened before this release has no "ID checked" button: it shows these words, so they say what to do.
NEEDED_MESSAGE = ('An 18+ item is on this sale. Check ID, then tap ID checked. '
                  'If you see no ID checked button, refresh this page.')
X_WHITE_ELEPHANT_KEY = 'pos.id_check_x_white_elephant'


def line_ids(cart) -> list[int]:
    """The sale's 18+ lines, in ring order."""
    from apps.pos.models import CartLine
    from apps.thriftplus.models import RestrictedProduct

    rows = list(CartLine.objects.filter(cart_id=cart.pk).order_by('pk')
                .values_list('pk', 'line_kind', 'item__product_id', 'meta'))
    products = {product for _pk, kind, product, _meta in rows if kind == CartLine.LINE_KIND_ITEM and product}
    marked = set(RestrictedProduct.objects.filter(product_id__in=products).values_list('product_id', flat=True)) \
        if products else set()
    x_rated = _x_rated(_special(meta) for _pk, _kind, _product, meta in rows)
    return [pk for pk, kind, product, meta in rows
            if (kind == CartLine.LINE_KIND_ITEM and product in marked) or _special(meta) in x_rated]


def _special(meta) -> int | None:
    """The special (pink tag row) a line was rung from, if any."""
    raw = meta.get('special_item') if isinstance(meta, dict) else None
    return raw if isinstance(raw, int) and not isinstance(raw, bool) else None


def _x_rated(special_ids) -> set[int]:
    """Of these specials, the X-rated White Elephant ones: their tag says ADULTS 18+."""
    from apps.pos.models import SpecialItem

    ids = {pk for pk in special_ids if pk}
    if not ids or not x_white_elephant_on():
        return set()
    return set(SpecialItem.objects.filter(pk__in=ids, tag_cheeky=True).values_list('pk', flat=True))


def x_white_elephant_on() -> bool:
    """The switch for the X-rated White Elephant ID check. Off unless the AppSetting is true."""
    from apps.core.models import AppSetting

    value = AppSetting.objects.filter(key=X_WHITE_ELEPHANT_KEY).values_list('value', flat=True).first()
    return value is True or str(value).lower() in ('true', '1', 'yes', 'on')


def needed(cart) -> bool:
    """Payment waits: an 18+ line is on the sale and nobody has tapped ID checked."""
    return cart.id_checked_at is None and bool(line_ids(cart))


def confirm(cart, user) -> None:
    """The one tap: ID checked, by whom and when. Once per sale (a second tap changes nothing)."""
    if cart.id_checked_at is not None:
        return
    cart.id_checked_by, cart.id_checked_at = user, timezone.now()
    cart.save(update_fields=['id_checked_by', 'id_checked_at'])


def block(cart) -> dict:
    """What the register reads: the 18+ lines, whether payment waits, and who checked."""
    ids = line_ids(cart)
    by = cart.id_checked_by
    return {
        'line_ids': ids,
        'needed': bool(ids) and cart.id_checked_at is None,
        'checked_at': cart.id_checked_at.isoformat() if cart.id_checked_at else None,
        'checked_by': (by.first_name or by.full_name or by.username) if by else '',
    }
