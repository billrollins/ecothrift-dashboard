"""Light box API (`/api/lightbox/`): the 100-photo test and V2's Print (Dash Update #264). Staff only.

The page takes the photo and posts it here; the AI question runs in a background thread and the page asks
``items/<id>/`` until the pick is there (a request never waits on the AI: the router cuts a request at 30 seconds).
"""
import json

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsTeamMember
from apps.inventory.models import PurchaseOrder

from .models import LightBoxItem
from .services import candidates, codes as code_svc, match, photos, printing, results

PARSERS = [MultiPartParser, FormParser, JSONParser]
STAFF = [IsAuthenticated, IsTeamMember]
DEFAULT_ORDER_NUMBER = 'WLMRT-ORC-KLRT'      # the Walmart load on the floor (Bill 2026-12-08)
ORDER_SWITCH = 'lightbox_order_number'       # AppSetting: another order number to test on
MAX_UPLOAD = 15 * 1024 * 1024


def _err(detail, code='invalid', status=400):
    return Response({'detail': detail, 'code': code}, status=status)


def _order(request) -> PurchaseOrder | None:
    """The order under test: ``?order=<id>`` (or the same field in the body), else the switch, else the default."""
    from apps.core.models import AppSetting

    raw = request.query_params.get('order') or request.data.get('order')
    if raw:
        return PurchaseOrder.objects.filter(pk=raw).first() if str(raw).isdigit() else None
    number = AppSetting.objects.filter(key=ORDER_SWITCH).values_list('value', flat=True).first()
    number = number if isinstance(number, str) and number.strip() else DEFAULT_ORDER_NUMBER
    return PurchaseOrder.objects.filter(order_number=number.strip()).first()


def _codes(request) -> list[str]:
    """Codes from the body: a JSON list, a JSON string of a list (multipart), or repeated fields."""
    raw = request.data.get('codes')
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            raw = request.data.getlist('codes') if hasattr(request.data, 'getlist') else [raw]
    return code_svc.clean_list(raw if isinstance(raw, list) else [])


def _photo(request) -> bytes | None:
    upload = request.FILES.get('photo')
    if upload is None:
        return None
    if upload.size > MAX_UPLOAD:
        raise photos.PhotoError('That photo is too large.')
    return upload.read()


def _add(item: LightBoxItem, request, *, default_role: str) -> None:
    """Put the request's photo and codes on the item, then ask."""
    raw = _photo(request)
    if raw is not None:
        role = request.data.get('role') or default_role
        photos.save_photo(item, raw, role=role)
    new = [c for c in _codes(request) if c not in (item.codes or [])]
    if new:
        item.codes = [*(item.codes or []), *new][:code_svc.MAX_CODES]
    item.save(update_fields=['photos', 'codes', 'updated_at'])
    match.ask(item)


@api_view(['GET'])
@permission_classes(STAFF)
def state(request):
    """The order under test and its numbers so far. Also warms the line search for the first item."""
    order = _order(request)
    if order is None:
        return _err('That order is not on file.', 'no_order', 404)
    lines = candidates.order_lines(order.pk)
    candidates.warm(order.pk)
    return Response({
        'order': {'id': order.pk, 'number': order.order_number, 'vendor': order.vendor.name if order.vendor_id else '',
                  'lines': len(lines), 'open_lines': sum(1 for ln in lines if ln['open'])},
        'answered': LightBoxItem.objects.filter(
            purchase_order=order, verdict__in=(LightBoxItem.VERDICT_YES, LightBoxItem.VERDICT_NO)).count(),
        'max_photos': photos.MAX_PHOTOS,
    })


@api_view(['POST'])
@permission_classes(STAFF)
@parser_classes(PARSERS)
def items(request):
    """A new item: its first photo, its first codes, or both. The question starts at once."""
    order = _order(request)
    if order is None:
        return _err('That order is not on file.', 'no_order', 404)
    try:
        with transaction.atomic():
            item = LightBoxItem.objects.create(purchase_order=order, created_by=request.user,
                                               started_at=timezone.now())
            _add(item, request, default_role=photos.ROLE_FRONT)
    except (photos.PhotoError, match.LightBoxError) as exc:
        return _err(str(exc))
    return Response(match.item_payload(item), status=201)


@api_view(['GET'])
@permission_classes(STAFF)
def item_detail(request, pk):
    printing.expire()                 # a tag no desk took shows as failed, not as printing forever
    return Response(match.item_payload(get_object_or_404(LightBoxItem, pk=pk)))


@api_view(['POST'])
@permission_classes(STAFF)
@parser_classes(PARSERS)
def item_more(request, pk):
    """More for the same item: another photo, more codes, or just "ask again" after a failed question."""
    try:
        with transaction.atomic():
            item = get_object_or_404(LightBoxItem.objects.select_for_update(), pk=pk)
            _add(item, request, default_role=photos.ROLE_ANGLE)
    except (photos.PhotoError, match.LightBoxError) as exc:
        return _err(str(exc))
    return Response(match.item_payload(item))


@api_view(['POST'])
@permission_classes(STAFF)
@parser_classes([JSONParser])
def item_verdict(request, pk):
    """Yes (the pick is right) or No with the right answer: {yes, kind: line|product|none, id}."""
    yes = request.data.get('yes') is True
    answer_id = request.data.get('id')
    try:
        with transaction.atomic():
            item = get_object_or_404(LightBoxItem.objects.select_for_update(), pk=pk)
            match.verdict(item, yes=yes, answer_kind=str(request.data.get('kind') or ''),
                          answer_id=int(answer_id) if str(answer_id or '').isdigit() else None)
    except match.LightBoxError as exc:
        return _err(str(exc))
    return Response(match.item_payload(item))


@api_view(['POST'])
@permission_classes(STAFF)
def item_drop(request, pk):
    with transaction.atomic():
        item = get_object_or_404(LightBoxItem.objects.select_for_update(), pk=pk)
        match.drop(item)
    return Response(match.item_payload(item))


@api_view(['GET'])
@permission_classes(STAFF)
def lines(request):
    """The person's own search of the truck's lines after No: words, a row number or a code."""
    order = _order(request)
    if order is None:
        return _err('That order is not on file.', 'no_order', 404)
    found = candidates.search_lines(order.pk, request.query_params.get('q') or '')
    return Response({'results': [match.shown(c) for c in found]})


@api_view(['GET'])
@permission_classes(STAFF)
def result_numbers(request):
    order = _order(request)
    if order is None:
        return _err('That order is not on file.', 'no_order', 404)
    return Response({'summary': results.summary(order.pk), 'recent': results.recent(order.pk)})


@api_view(['POST'])
@permission_classes(STAFF)
@parser_classes([JSONParser])
def item_print(request, pk):
    """Print: {station, retail_check?}. Checks one unit in on the answer's line (taking the pick as Yes when it has no
    answer yet) and sends its tag to the station. A retail that needs a look first answers 409 with the check."""
    from apps.inventory.services.tag_retail import RetailCheckNeeded

    try:
        with transaction.atomic():
            item = get_object_or_404(LightBoxItem.objects.select_for_update(), pk=pk)
            printing.print_item(item, request.user, station_id=request.data.get('station'),
                                retail_check=str(request.data.get('retail_check') or ''),
                                request_key=str(request.data.get('key') or ''))
    except RetailCheckNeeded as exc:
        return Response({'detail': str(exc), **exc.payload}, status=409)
    except (printing.PrintError, match.LightBoxError) as exc:
        return _err(str(exc))
    return Response(match.item_payload(LightBoxItem.objects.get(pk=pk)))


@api_view(['GET'])
@permission_classes(STAFF)
def print_stations(request):
    """The printers a phone can pick right now."""
    return Response({'stations': printing.stations()})


@api_view(['POST'])
@permission_classes(STAFF)
@parser_classes([JSONParser])
def print_heartbeat(request):
    """A desk with Print for phones on: {key, name, printer, ready}. Answers the jobs it should print now."""
    try:
        jobs = printing.heartbeat(request.user, key=request.data.get('key'), name=request.data.get('name'),
                                  printer=request.data.get('printer') or '', ready=request.data.get('ready') is not False)
    except printing.PrintError as exc:
        return _err(str(exc))
    return Response({'jobs': jobs})


@api_view(['POST'])
@permission_classes(STAFF)
@parser_classes([JSONParser])
def print_job_done(request, pk):
    """The desk's answer for one job: {key, ok, error}."""
    try:
        job = printing.finish(request.user, pk, key=request.data.get('key'), ok=request.data.get('ok') is True,
                              error=str(request.data.get('error') or ''))
    except printing.PrintError as exc:
        return _err(str(exc))
    return Response(printing.job_payload(job))
