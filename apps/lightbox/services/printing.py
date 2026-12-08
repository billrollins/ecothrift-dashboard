"""Print for phones (light box V2, Bill 2026-12-08).

A phone cannot reach a print server: the print server listens only on its own computer (127.0.0.1:8888), and the
store's label printers run through Windows drivers. So a desk computer prints for the phones: Dash open there with
**Print for phones** on (Settings > Printing) asks ``heartbeat`` every few seconds, takes the jobs phones queued for
it, prints them through its own print server the way that computer prints any price tag, and reports back.

**Print** on the phone checks one unit in on the answer's line (the same check-in as the Item Processor: the line's
price, its retail check, its product) and queues that unit's tag for the station the phone picked. A line decided
again later moves the item without a new tag (Bill: the tag comes first, the line can be fixed afterwards).
"""
from __future__ import annotations

import re
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone

from ..models import LightBoxItem, PrintJob, PrintStation

ONLINE_FOR = timedelta(seconds=30)    # a station that asked this recently is online
SENT_FOR = timedelta(seconds=90)      # a job a station took and never answered by then has failed
QUEUED_FOR = timedelta(minutes=2)     # a job no station took by then has failed
JOBS_PER_ASK = 5
KEY_RE = re.compile(r'^[A-Za-z0-9-]{8,40}$')


class PrintError(ValueError):
    """A print the page should explain (the message is for the person)."""


def _online(qs=None):
    qs = PrintStation.objects.all() if qs is None else qs
    return qs.filter(ready=True, last_seen__gte=timezone.now() - ONLINE_FOR)


def station_payload(station: PrintStation) -> dict[str, Any]:
    return {'id': station.pk, 'name': station.name, 'printer': station.printer}


def stations() -> list[dict[str, Any]]:
    """The printers a phone can pick: the desks that asked in the last 30 seconds with their print server up."""
    return [station_payload(s) for s in _online()]


def expire() -> None:
    """Jobs that will never print: taken and not answered, or never taken."""
    now = timezone.now()
    PrintJob.objects.filter(status=PrintJob.STATUS_SENT, sent_at__lt=now - SENT_FOR).update(
        status=PrintJob.STATUS_FAILED, error='The desk did not say it printed. Print again.', finished_at=now)
    PrintJob.objects.filter(status=PrintJob.STATUS_QUEUED, created_at__lt=now - QUEUED_FOR).update(
        status=PrintJob.STATUS_FAILED, error='No desk took it. Is Dash open on that computer?', finished_at=now)


def heartbeat(user, *, key: str, name: str, printer: str = '', ready: bool = True) -> list[dict[str, Any]]:
    """A desk asks: it is online, and it takes the jobs waiting for it (each job goes to one asker only)."""
    key = str(key or '').strip()
    if not KEY_RE.match(key):
        raise PrintError('This computer has no print key. Turn Print for phones off and on again.')
    name = re.sub(r'\s+', ' ', str(name or '')).strip()[:60] or 'Desk'
    now = timezone.now()
    expire()
    with transaction.atomic():
        station, _new = PrintStation.objects.select_for_update().get_or_create(
            key=key, defaults={'name': name, 'opened_by': user})
        station.name, station.printer, station.ready = name, str(printer or '')[:200], bool(ready)
        station.last_seen, station.opened_by = now, user
        station.save(update_fields=['name', 'printer', 'ready', 'last_seen', 'opened_by'])
        if not station.ready:
            return []
        jobs = list(PrintJob.objects.select_for_update(skip_locked=True)
                    .filter(station=station, status=PrintJob.STATUS_QUEUED).order_by('id')[:JOBS_PER_ASK])
        for job in jobs:
            job.status, job.sent_at = PrintJob.STATUS_SENT, now
            job.save(update_fields=['status', 'sent_at'])
    return [{'id': j.pk, 'labels': j.labels, 'item_ids': j.item_ids} for j in jobs]


def finish(user, job_id: int, *, key: str, ok: bool, error: str = '') -> PrintJob:
    """The desk says how a job went. A printed job marks its items' labels printed."""
    from apps.inventory.models import Item

    with transaction.atomic():
        job = PrintJob.objects.select_for_update().select_related('station').filter(pk=job_id).first()
        if job is None or job.station.key != str(key or '').strip():
            raise PrintError('That print job is not this computer\'s.')
        if job.status in (PrintJob.STATUS_PRINTED, PrintJob.STATUS_FAILED) and not (ok and job.status == PrintJob.STATUS_FAILED):
            return job                    # answered already (a late "printed" still wins over a timeout)
        now = timezone.now()
        job.status = PrintJob.STATUS_PRINTED if ok else PrintJob.STATUS_FAILED
        job.error = '' if ok else (str(error or '').strip()[:300] or 'The printer did not print it.')
        job.finished_at = now
        job.save(update_fields=['status', 'error', 'finished_at'])
        if ok and job.item_ids:
            Item.objects.filter(pk__in=job.item_ids).update(label_printed_at=now, updated_at=now)
    return job


def _station(station_id) -> PrintStation:
    station = _online().filter(pk=station_id).first() if str(station_id or '').isdigit() else None
    if station is None:
        raise PrintError('That printer is offline. Open Dash on its computer, or pick another printer.')
    return station


def queue(user, *, station: PrintStation, item_ids: list[int], lightbox_item: LightBoxItem | None = None,
          request_key: str | None = None) -> PrintJob:
    """Hold these items' tags for the station. The labels carry what the tag shows, read now."""
    from apps.inventory.services.processing_workspace import printed_items_preview

    labels = printed_items_preview(item_ids)
    if not labels:
        raise PrintError('There is no tag to print.')
    return PrintJob.objects.create(station=station, lightbox_item=lightbox_item, item_ids=list(item_ids),
                                   labels=labels, created_by=user, request_key=request_key or None)


def _request_key(value) -> str | None:
    value = str(value or '').strip()
    return value if KEY_RE.match(value) else None


def print_item(item: LightBoxItem, user, *, station_id, retail_check: str = '', request_key: str = '') -> PrintJob:
    """Print on the phone: the pick is taken as Yes when it has no answer yet, one unit is checked in on the answer's
    line (once; Print again reprints the same unit), and its tag is queued for the station.

    One tap is one unit and one tag: the phone sends a key per tap, and the same key again (a double tap, a retry after
    a lost connection) gets the same job. A tag still waiting for its desk is never queued twice. The caller holds the
    item's row lock (``select_for_update``), so two taps at once run one after the other.

    Raises ``PrintError``, or the check-in's ``RetailCheckNeeded`` when the retail must be confirmed first.
    """
    from apps.inventory.models import ItemHistory
    from apps.inventory.models import ProcessingRow
    from apps.inventory.processing_ops import ProcessingDataRequired, processing_row_check_in
    from apps.inventory.services.tag_retail import RetailCheckNeeded

    from . import match

    key = _request_key(request_key)
    if key:
        same = PrintJob.objects.filter(request_key=key).first()
        if same is not None:
            if same.lightbox_item_id != item.pk:
                raise PrintError('That print was for another item.')
            return same
    expire()
    waiting = item.print_jobs.filter(status__in=(PrintJob.STATUS_QUEUED, PrintJob.STATUS_SENT)).first()
    if waiting is not None:
        return waiting                    # its tag is on the way: Print again waits for it to print or fail
    station = _station(station_id)
    if item.verdict == LightBoxItem.VERDICT_DROPPED:
        raise PrintError('This item was started over.')
    if item.inventory_item_id is None:
        if not item.verdict:
            if item.pick_kind != LightBoxItem.KIND_LINE:
                raise PrintError('Choose the line first.')
            match.verdict(item, yes=True)
        if item.answer_kind != LightBoxItem.KIND_LINE or not item.answer_row_id:
            raise PrintError('Print needs a line of this truck. Check this one in with Add item.')
        row = ProcessingRow.objects.filter(pk=item.answer_row_id).values('condition').first() or {}
        data = {'quantity': 1, 'condition': row.get('condition') or None, 'retail_check': retail_check or ''}
        try:
            done = processing_row_check_in(user, item.purchase_order, item.answer_row_id, data)
        except RetailCheckNeeded:
            raise
        except (ProcessingDataRequired, ValueError, ProcessingRow.DoesNotExist) as exc:
            raise PrintError(str(exc) or 'This line cannot be checked in.') from exc
        item.inventory_item_id = done['items'][0]['id']
        item.save(update_fields=['inventory_item', 'updated_at'])
        how = {'code': 'by code', 'ai': 'by photo'}.get(item.pick_from, '')
        if (item.answer_kind, item.answer_row_id) != (item.pick_kind, item.pick_row_id):
            how = 'chosen by hand'
        tries = item.tries.count()
        ItemHistory.objects.create(
            item_id=item.inventory_item_id, event_type='note', created_by=user,
            note=f'Checked in by the light box (item {item.pk}, {tries} {"try" if tries == 1 else "tries"}, '
                 f'{how or "chosen"}).')
    return queue(user, station=station, item_ids=[item.inventory_item_id], lightbox_item=item, request_key=key)


def job_payload(job: PrintJob | None) -> dict[str, Any] | None:
    if job is None:
        return None
    return {'id': job.pk, 'status': job.status, 'error': job.error, 'station': job.station.name,
            'at': job.created_at.isoformat()}
