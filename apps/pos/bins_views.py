"""Processing > THE BINS (Dash Update #322, owner 2026-12-17): scan an item, see its week, put it in the bins and print
its pink bin label; the list of what is in the bins, with Reprint and Take out. Staff only."""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsEmployee

from .models import BinItem
from .services import bins


def _item(raw):
    from apps.inventory.models import Item
    from apps.inventory.services.scan_code import sku_from_scan

    code = sku_from_scan(raw)
    if bins.is_bin_code(code):
        code = code[len(bins.PREFIX):]
    return Item.objects.select_related('product').filter(sku__iexact=code).first() if code else None


def _info(item) -> dict:
    row = BinItem.objects.filter(item=item).first()
    now, most = bins.cap_for(item)
    return {
        'sku': item.sku, 'title': item.product.title if item.product_id else '', 'price': f'{item.price:.2f}',
        'retail': f'{item.retail:.2f}' if item.retail is not None else None, 'status': item.status,
        'in_bins': row is not None, 'week': bins.ladder(item), 'tag': bins.tag_data(item),
        'product_in_bins': now, 'product_most': most, 'guide': bins.guide(item),
        'age_18': bins.is_18(item),  # 18+ (#327): the converter stops before the label
    }


def _row(r: BinItem) -> dict:
    item = r.item
    return {
        'sku': item.sku, 'title': item.product.title if item.product_id else '', 'status': item.status,
        'price': f'{item.price:.2f}', 'today_member': f'{bins.day_price(item, member=True):.2f}',
        'today_non_member': f'{bins.day_price(item, member=False):.2f}', 'at': r.created_at.isoformat(),
        'by': (r.created_by.first_name or r.created_by.username) if r.created_by else '', 'tag': bins.tag_data(item),
    }


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsEmployee])
def bins_view(request):
    """What is in THE BINS (unsold first, newest first), today's day and bin week."""
    rows = (BinItem.objects.select_related('item__product', 'created_by').order_by('item__status', '-created_at')[:500])
    today = bins.today()
    return Response({'day': bins.DAY_NAMES[today.weekday()], 'week_start': bins.week_start(today).isoformat(),
                     'count': BinItem.objects.exclude(item__status='sold').count(), 'rows': [_row(r) for r in rows]})


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsEmployee])
def bins_item_view(request):
    """Step 1: the scanned item, its week of bin prices and whether it is in the bins already."""
    item = _item(request.query_params.get('code'))
    if item is None:
        return Response({'detail': 'No item with that tag.', 'code': 'NOT_FOUND'}, status=status.HTTP_404_NOT_FOUND)
    return Response(_info(item))


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsEmployee])
def bins_add_view(request):
    """Step 2: put the item in THE BINS; answers the item that went in (a new copy with ``on_problem: new``) with its
    label to print, ``how`` (added, new, anyway) and ``scanned`` (the SKU scanned). An 18+ item is refused with
    ``AGE_18`` until the request says ``allow_18: true`` (the one-tap override, any staff member; #327)."""
    item = _item(request.data.get('sku'))
    if item is None:
        return Response({'detail': 'No item with that tag.', 'code': 'NOT_FOUND'}, status=status.HTTP_404_NOT_FOUND)
    try:
        row, how = bins.convert(item, request.user, on_problem=str(request.data.get('on_problem') or 'warn'),
                                allow_18=request.data.get('allow_18') is True)
    except bins.BinError as exc:
        return Response({'detail': str(exc), 'code': exc.code}, status=status.HTTP_400_BAD_REQUEST)
    return Response({**_info(row.item), 'how': how, 'scanned': item.sku})


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsEmployee])
def bins_remove_view(request):
    """Take an item out: the register charges its tag again and it returns to the website."""
    item = _item(request.data.get('sku'))
    row = BinItem.objects.filter(item=item).select_related('item').first() if item else None
    if row is None:
        return Response({'detail': 'That item is not in THE BINS.', 'code': 'NOT_IN_BINS'},
                        status=status.HTTP_400_BAD_REQUEST)
    bins.remove(row, request.user)
    return Response({'sku': item.sku})
