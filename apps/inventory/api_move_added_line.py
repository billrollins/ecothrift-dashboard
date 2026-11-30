"""
Move an Added line to another order (Dash Update #240, services/move_added_line.py). Same people as check-in.

GET  /api/inventory/orders/<po>/processing-rows/<row>/move/?search=   the orders to pick from
POST /api/inventory/orders/<po>/processing-rows/<row>/move/           {to_order_id}
"""
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsStaff
from apps.inventory.models import PurchaseOrder
from apps.inventory.services import move_added_line


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, IsStaff])
def move_added_line_view(request, po_id: int, row_id: int):
    order = get_object_or_404(PurchaseOrder, pk=po_id)
    try:
        if request.method == 'GET':
            return Response(move_added_line.choices(order, row_id, request.query_params.get('search') or ''))
        raw = request.data if hasattr(request.data, 'get') else {}
        return Response(move_added_line.move(request.user, order, row_id, raw.get('to_order_id')))
    except move_added_line.MoveLineError as e:
        return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
