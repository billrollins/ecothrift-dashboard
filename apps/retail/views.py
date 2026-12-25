"""Retail API (``/api/retail/``), staff: the Needs attention list and Quick reprice > AI choose (owner 2026-12-24). The
shapes are ``frontend/src/api/retail.api.ts``; an error is ``{detail, code}``."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsStaff

from .models import Pick
from .services import attention, moves

STAFF = [IsAuthenticated, IsStaff]
ACTIONS = (Pick.BINS, Pick.PRICE)


def _say(work) -> Response:
    """The answer of ``work``, or why it was refused."""
    try:
        return Response(work())
    except moves.RetailError as exc:
        return Response({'detail': str(exc), 'code': exc.code, **exc.extra}, status=exc.status)


def _action(value, *, needed: bool = True) -> str | None:
    if value in ACTIONS or (not needed and value in (None, '')):
        return value or None
    raise moves.RetailError('Choose THE BINS or New Price.', 'BAD_ACTION')


def _old_price(value) -> Decimal:
    """The Price a row or an item had, as the page got it."""
    try:
        price = Decimal(str(value)).quantize(Decimal('0.01'))
        if price.is_finite():
            return price
    except InvalidOperation:
        pass
    raise moves.RetailError('Which Price?', 'BAD_REQUEST')


def _ids(value) -> list[int]:
    try:
        if isinstance(value, list):
            return [int(v) for v in value]
    except (TypeError, ValueError):
        pass
    raise moves.RetailError('Which items?', 'BAD_REQUEST')


def _typed(value):
    """The new Price a person sent; None when there is none (the pick's is used). 0 is one, and is refused."""
    return None if value in (None, '') else value


@api_view(['GET'])
@permission_classes(STAFF)
def attention_view(request):
    """The list: ``q``, ``category``, ``pick`` (bins | price), ``sort`` (money | units | price | days), ``start`` (0 on)."""
    q = request.query_params
    pick, start = q.get('pick', ''), q.get('start', '')
    return Response(attention.listing(q=q.get('q', ''), category=q.get('category', ''), pick=pick if pick in ACTIONS else '',
                                      sort=q.get('sort', ''), start=int(start) if start.isdecimal() else 0))


@api_view(['GET'])
@permission_classes(STAFF)
def attention_count_view(request):
    """Units and products that need attention, for the menu badge."""
    return Response(attention.count())


@api_view(['POST'])
@permission_classes(STAFF)
def attention_act_view(request):
    """Do one row: ``{product_id, price, action, new_price?}``. Answers what changed and the labels to print."""
    d = request.data
    return _say(lambda: moves.act(_ids([d.get('product_id')])[0], _old_price(d.get('price')), _action(d.get('action')),
                                  request.user, _typed(d.get('new_price'))))


@api_view(['POST'])
@permission_classes(STAFF)
def attention_undo_view(request):
    """Put items back: ``{action, item_ids, old_price}``."""
    d = request.data
    return _say(lambda: moves.undo(_action(d.get('action')), _ids(d.get('item_ids')), _old_price(d.get('old_price')), request.user))


@api_view(['POST'])
@permission_classes(STAFF)
def choose_view(request):
    """One scanned item: ``{sku, to?, new_price?}``. No ``to``: the AI chooses."""
    d = request.data
    return _say(lambda: moves.choose_item(d.get('sku'), request.user, to=_action(d.get('to'), needed=False),
                                          new=_typed(d.get('new_price'))))


@api_view(['POST'])
@permission_classes(STAFF)
def choose_switch_view(request):
    """The other choice for an item just done: ``{sku, to, new_price?}``."""
    d = request.data
    return _say(lambda: moves.switch(d.get('sku'), request.user, _action(d.get('to')), _typed(d.get('new_price'))))
