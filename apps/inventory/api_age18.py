"""
18+ items (owner 2026-12-18, Dash Update #327): the mark staff set in Preprocessing and Processing
(``apps.thriftplus.services.restricted``). Same people as Processing check-in (staff).

GET  /api/inventory/age18/?product_id=&processing_row_id=   is this product (or this Processing line) 18+?
POST /api/inventory/age18/   {product_id, on, processing_row_id?}   mark or unmark a product (the check-in switch)
GET  /api/inventory/age18/lines/?order=                     the row numbers of an order's 18+ manifest lines
POST /api/inventory/age18/lines/   {order, row, on}         mark or unmark one manifest line (and its product, if known)
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsStaff
from apps.thriftplus.services import restricted


def _int(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _bad(message: str):
    return Response({'detail': message}, status=status.HTTP_400_BAD_REQUEST)


def _row(row_id):
    from apps.inventory.models import ProcessingRow

    if row_id is None:
        return None
    return (ProcessingRow.objects.filter(pk=row_id)
            .values('purchase_order_id', 'manifest_row__row_number', 'matched_product_id').first())


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, IsStaff])
def age18_view(request):
    from apps.inventory.models import Product

    if request.method == 'POST':
        product_id = _int(request.data.get('product_id'))
        on = restricted.as_choice(request.data.get('on'))
        if product_id is None or not Product.objects.filter(pk=product_id).exists():
            return Response({'detail': 'No such product.'}, status=status.HTTP_404_NOT_FOUND)
        if on is None:
            return _bad('Say on or off.')
        row = _row(_int(request.data.get('processing_row_id'))) or {}
        return Response({'age_18': restricted.at_check_in(
            product_id, request.user, order_id=row.get('purchase_order_id'),
            row_number=row.get('manifest_row__row_number'), choice=on)})

    product_id = _int(request.query_params.get('product_id'))
    row_id = _int(request.query_params.get('processing_row_id'))
    on = restricted.is_18(product_id)
    if not on and row_id is not None:
        row = _row(row_id)
        if row is not None:
            on = (restricted.is_18(row['matched_product_id']) if product_id is None else False) or (
                row['manifest_row__row_number'] is not None
                and restricted.line_is_18(row['purchase_order_id'], row['manifest_row__row_number']))
    return Response({'age_18': bool(on)})


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, IsStaff])
def age18_lines_view(request):
    from apps.inventory.models import ManifestRow, PreprocessingRow, PurchaseOrder
    from apps.prep_steps.models import PrepLine

    source = request.data if request.method == 'POST' else request.query_params
    order_id = _int(source.get('order'))
    if order_id is None or not PurchaseOrder.objects.filter(pk=order_id).exists():
        return Response({'detail': 'No such order.'}, status=status.HTTP_404_NOT_FOUND)
    if request.method == 'POST':
        row = _int(request.data.get('row'))
        if row is None or row < 0:
            return _bad('Bad row.')
        on = restricted.as_choice(request.data.get('on'))
        if on is None:
            return _bad('Say on or off.')
        known = (ManifestRow.objects.filter(purchase_order_id=order_id, row_number=row).exists()
                 or PreprocessingRow.objects.filter(purchase_order_id=order_id, row_number=row).exists()
                 or PrepLine.objects.filter(run__purchase_order_id=order_id, row_number=row).exists())
        if not known:
            return _bad('No such row.')
        restricted.set_line(order_id, row, on, request.user)
    return Response({'rows': restricted.line_rows(order_id)})
