"""Processing > Specials (Dash Update #285, owner 2026-12-11): pick a deal (2026 White Elephant), print its generic tags,
or convert an item into a gift and print its tag. Staff only."""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsEmployee

from .models import SpecialItem, WrappedGift
from .services import white_elephant as we


def _row(s: SpecialItem) -> dict:
    return {
        'id': s.pk, 'code': s.code, 'name': s.name, 'price': f'{s.price:.2f}', 'type': s.tag_type,
        'cheeky': s.tag_cheeky, 'order': s.purchase_order.order_number if s.purchase_order_id else '',
        'tag': we.tag_data(s, s.code),
    }


def _gift(g: WrappedGift) -> dict:
    item = g.item
    return {
        'sku': item.sku, 'title': item.product.title if item.product_id else '', 'status': item.status,
        'special_id': g.special_id, 'special': g.special.name, 'old_price': f'{g.old_price:.2f}',
        'at': g.created_at.isoformat(), 'by': (g.created_by.first_name or g.created_by.username) if g.created_by else '',
        'tag': we.tag_data(g.special, we.gift_code(item)),
    }


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsEmployee])
def specials_view(request):
    """The deals with printed tags, each with its rows, and the latest wrapped gifts."""
    deals: dict[str, list] = {}
    for s in SpecialItem.objects.filter(active=True, code__isnull=False).select_related('purchase_order'):
        deals.setdefault(s.deal or 'Specials', []).append(_row(s))
    gifts = (WrappedGift.objects.select_related('item__product', 'special', 'created_by')
             .order_by('-created_at')[:100])
    return Response({'deals': [{'name': k, 'rows': v} for k, v in deals.items()],
                     'gifts': [_gift(g) for g in gifts]})


def _item(raw):
    from apps.inventory.models import Item
    from apps.inventory.services.scan_code import sku_from_scan

    code = sku_from_scan(raw)
    if we.is_special_code(code):
        code = code[len(we.PREFIX):]
    return Item.objects.select_related('product').filter(sku__iexact=code).first() if code else None


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsEmployee])
def specials_item_view(request):
    """Convert, step 1: the scanned item (and whether it is wrapped already)."""
    item = _item(request.query_params.get('code'))
    if item is None:
        return Response({'detail': 'No item with that tag.', 'code': 'NOT_FOUND'}, status=status.HTTP_404_NOT_FOUND)
    gift = WrappedGift.objects.filter(item=item).select_related('special').first()
    return Response({'sku': item.sku, 'title': item.product.title if item.product_id else '', 'price': f'{item.price:.2f}',
                     'retail': f'{item.retail:.2f}' if item.retail is not None else None, 'status': item.status,
                     'wrapped_as': gift.special.name if gift else None})


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsEmployee])
def specials_convert_view(request):
    """Convert, step 2: wrap the item as the picked special; answers the gift with its tag to print."""
    item = _item(request.data.get('sku'))
    special = SpecialItem.objects.filter(pk=request.data.get('special_id'), active=True).first()
    if item is None or special is None:
        return Response({'detail': 'Scan an item and pick a type and price.', 'code': 'MISSING'},
                        status=status.HTTP_400_BAD_REQUEST)
    try:
        gift = we.convert(item, special, request.user)
    except we.SpecialError as exc:
        return Response({'detail': str(exc), 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
    return Response(_gift(WrappedGift.objects.select_related('item__product', 'special', 'created_by').get(pk=gift.pk)))


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsEmployee])
def specials_unwrap_view(request):
    """Undo a convert: the old price comes back and the item returns to the website."""
    item = _item(request.data.get('sku'))
    gift = WrappedGift.objects.filter(item=item).select_related('item', 'special').first() if item else None
    if gift is None:
        return Response({'detail': 'That item is not wrapped.', 'code': 'NOT_WRAPPED'}, status=status.HTTP_400_BAD_REQUEST)
    item = we.undo(gift, request.user)
    return Response({'sku': item.sku, 'price': f'{item.price:.2f}'})
