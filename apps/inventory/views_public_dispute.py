"""The B-Stock dispute page: ``/dispute/<token>/`` (no sign-in; the link is the key). See services/bstock_disputes.py."""

from __future__ import annotations

from django.http import Http404, HttpResponse, HttpResponseRedirect, StreamingHttpResponse
from django.shortcuts import render
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_GET

from apps.inventory.models import BStockDispute, BStockDisputeEvent, ReceivingAttachment
from apps.inventory.services import bstock_disputes as svc


def _dispute(token: str) -> BStockDispute:
    dispute = BStockDispute.objects.select_related('purchase_order').filter(token=token).first()
    if dispute is None:
        raise Http404('No such dispute.')
    return dispute


def _link(request, dispute: BStockDispute) -> str:
    return request.build_absolute_uri(f'/dispute/{dispute.token}/')


def _private(response: HttpResponse) -> HttpResponse:
    response['X-Robots-Tag'] = 'noindex, nofollow'
    response['Cache-Control'] = 'private, no-store'
    response['Referrer-Policy'] = 'no-referrer'
    return response


@require_GET
@xframe_options_sameorigin      # shown as B-Stock sees it inside Dash
def dispute_page(request, token: str):
    dispute = _dispute(token)
    payload = svc.dispute_payload(dispute)
    svc.log_event(dispute, request, BStockDisputeEvent.KIND_VIEW)
    groups = svc.photo_groups(dispute.purchase_order, payload)
    context = {
        'dispute': dispute,
        'p': payload,
        'manifest': svc.manifest_view(dispute.purchase_order, payload),
        'photo_groups': groups,
        'photo_lines': {g['anchor'][5:]: len(g['photos']) for g in groups if g['anchor']},
        'from_q': '?from=dash' if request.GET.get('from') == 'dash' else '',
    }
    return _private(render(request, 'inventory/bstock_dispute.html', context))


@require_GET
def dispute_photo(request, token: str, attachment_id: int):
    dispute = _dispute(token)
    att = (
        ReceivingAttachment.objects.select_related('s3_file')
        .filter(pk=attachment_id, receiving__purchase_order=dispute.purchase_order)
        .first()
    )
    if att is None or not att.s3_file_id or not att.s3_file.url:
        raise Http404('No such photo.')
    svc.log_event(dispute, request, BStockDisputeEvent.KIND_PHOTO, f'{att.kind} {att.pallet_number or ""} {att.side}'.strip())
    return _private(HttpResponseRedirect(att.s3_file.url))


@require_GET
def dispute_line_photo(request, token: str, photo_id: int):
    """A photo of one affected line's problem (Dash Update #101), only if that line is on this dispute's list."""
    dispute = _dispute(token)
    payload = svc.dispute_payload(dispute)
    photo = next(
        (ph for group in svc.line_photos(dispute.purchase_order, payload) for ph in group['photos'] if ph['id'] == photo_id),
        None,
    )
    if photo is None or not photo['url']:
        raise Http404('No such photo.')
    svc.log_event(dispute, request, BStockDisputeEvent.KIND_PHOTO, photo['caption'])
    return _private(HttpResponseRedirect(photo['url']))


@require_GET
def dispute_xlsx(request, token: str):
    dispute = _dispute(token)
    payload = svc.dispute_payload(dispute)
    svc.log_event(dispute, request, BStockDisputeEvent.KIND_XLSX)
    data = svc.workbook_bytes(dispute, payload, _link(request, dispute))
    resp = HttpResponse(data, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = f'attachment; filename="{payload["order"]["order_number"]} dispute.xlsx"'
    return _private(resp)


@require_GET
def dispute_csv(request, token: str):
    dispute = _dispute(token)
    payload = svc.dispute_payload(dispute)
    svc.log_event(dispute, request, BStockDisputeEvent.KIND_CSV)
    resp = HttpResponse(svc.items_csv(payload), content_type='text/csv; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="{payload["order"]["order_number"]}-disputed-items.csv"'
    return _private(resp)


@require_GET
def dispute_zip(request, token: str):
    dispute = _dispute(token)
    payload = svc.dispute_payload(dispute)
    svc.log_event(dispute, request, BStockDisputeEvent.KIND_ZIP)
    resp = StreamingHttpResponse(
        svc.photos_zip_stream(dispute, payload, _link(request, dispute)), content_type='application/zip',
    )
    resp['Content-Disposition'] = f'attachment; filename="{payload["order"]["order_number"]} dispute packet.zip"'
    return _private(resp)
