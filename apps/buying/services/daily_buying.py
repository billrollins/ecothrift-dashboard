"""The daily buying round (Bill 2026-12-24): B-Stock orders in, preprocess them, review the live lots.

"every day go into bstock, check the orders, add them if they're not there, do pre-processing on them, and then do a
round of auction reviews and adding to dash."

1. **Orders:** with a live B-Stock login, the orders list; each order that is not a PO becomes one with its manifest
   (``bstock_orders``). Orders Grok Bot already sent become POs with no login at all (``intake``). An open PO whose
   manifest was missing gets it, from Grok's files, B-Stock, or the lot it won when Dash has its lines. Each PO is tied
   to that lot. A seller Dash has no vendor for is a note, never a new vendor.
2. **Preprocessing:** each open B-Stock order with a manifest and no Preprocessing run gets one: the Standard rules,
   retail and price. It stops before Send: a person checks the prices and sends the truck to Processing.
3. **Manifests:** with a live login, Costco's lots are read (B-Stock hides them from Dash's own search), then the
   manifests the Auctions page wants most are pulled (``live_lots.lots_to_pull``), waiting Get manifest taps first.
4. **Lots:** every live lot with a manifest is priced line by line (``lot_review``).

It runs once a day from the hourly Scheduler job (first hour at or after ``DAILY_HOUR``; a round that died is done again
the next hour), whenever the owner sends his B-Stock login (one sent while a round runs gets its own right after, when
that round found none), and on Run now. **It never signs in to B-Stock**: B-Stock asks for his password and a code, the login
he sends lasts about an hour, and Dash holds neither. Without a live login steps 1 and 3 use what Dash already has
and the run says so. Every B-Stock call keeps the existing limits (kill switch, back-off, hourly and daily caps).
An order or a truck that did not go in makes its step ``failed``, with the reason in its notes. Most rounds have no
login: for the two steps that need one the page shows what the last round that had one did, and when (``_shown``).

Off switch: AppSetting ``buying_daily_off`` (Admin > Settings > Buying). On, no round starts by itself; the lots are still
reviewed every hour and Run now still does one.
"""
from __future__ import annotations

import logging
import threading
import time
from contextlib import contextmanager
from datetime import timedelta
from typing import Any, Iterator

from django.db import close_old_connections, connections, transaction
from django.db.models import Q
from django.utils import timezone

from apps.buying.models import Auction, BStockToken, BuyingRun, ManifestPullJob, ManifestRequest, Marketplace
from apps.buying.services import bstock_calls
from apps.buying.services.bstock_token_store import current_token, token_status

logger = logging.getLogger(__name__)

DAILY_HOUR = 6
DAILY_TRIES = 3
PULSE_SECONDS = 30
STALE_AFTER = timedelta(minutes=3)
LONGEST = timedelta(hours=2)
PREP_DAYS = 60
PULL_MINUTES = 15
PULL_WAIT_SECONDS = 10
KEY_OFF = 'buying_daily_off'
STEPS = ('orders', 'prep', 'manifests', 'lots')
_LOCK = 804_217_320

OK, NEEDS_LOGIN, FAILED = 'ok', 'needs_login', 'failed'
NOT_CHECKED, NOT_PULLED = 'B-Stock not checked', 'No manifests pulled'


def _n(count: int, one: str, many: str = '') -> str:
    return f'{count} {one if count == 1 else (many or one + "s")}'


def is_off() -> bool:
    return bstock_calls.is_on(KEY_OFF)


# ── The four steps ───────────────────────────────────────────────────────────

def step_orders(user) -> dict[str, Any]:
    from apps.buying.services import bstock_orders, intake
    from apps.inventory.services.order_vendor_guess import order_prefix

    made_pos: list[dict[str, Any]] = []
    files: list[str] = []
    notes: list[str] = []
    missed: set[str] = set()  # orders that did not become a PO
    no_manifest: dict[str, str] = {}  # order -> why its PO has none yet
    status = OK

    def got_file(number: str, why: str) -> None:
        no_manifest.pop(number, None)
        if why:
            no_manifest[number] = why
        else:
            files.append(number)

    for row in intake.orders_payload()['new']:
        number = row['order_number']
        try:
            made = intake.create_po(number, user=user)
        except Exception as exc:  # noqa: BLE001 - one bad order never stops the rest
            logger.exception('daily buying: held order %s', number)
            notes.append(f'{number}: {exc}')
            missed.add(number)
            continue
        if not made['skipped']:
            made_pos.append({'id': made['po_id'], 'order_number': number})
        if made['manifest_note'] and not current_token():  # with a login, B-Stock is asked for it below
            no_manifest[number] = made['manifest_note']
    for number, why in intake.attach_held_manifests(user=user):
        got_file(number, why)
    intake.link_lots()
    if not current_token():
        status = NEEDS_LOGIN
    else:
        try:
            seen = bstock_orders.preview(missing=True)
            for order in seen['orders']:
                number = order['order_number']
                if not order['vendor_code'] and order['vendor_name'] in ('', 'B-Stock'):
                    notes.append(f'{number}: Dash does not know this seller. Add a vendor with the code {order_prefix(number)}.')
                    missed.add(number)
                    continue
                try:
                    made = bstock_orders.create_po(order, user=user)
                except Exception as exc:  # noqa: BLE001 - one bad order never stops the rest
                    if getattr(exc, 'code', '') == 'no_login':
                        raise
                    logger.exception('daily buying: order %s', number)
                    notes.append(f'{number}: {exc}')
                    missed.add(number)
                    continue
                if not made['skipped']:
                    made_pos.append({'id': made['po_id'], 'order_number': made['order_number']})
                if made['manifest_note']:
                    no_manifest[made['order_number']] = made['manifest_note']
            for order in seen['no_manifest']:
                got_file(order['order_number'], bstock_orders.add_manifest(order, user=user))
            if seen['more']:
                notes.append(f'{_n(seen["more"], "more order")} on B-Stock for the next round')
            if seen['unread']:
                notes.append(seen['unread'])
        except bstock_orders.OrdersError as exc:
            status = NEEDS_LOGIN if exc.code == 'no_login' else FAILED
            notes.append(str(exc))
    for number, why in intake.attach_lot_manifests(user=user):
        got_file(number, why)
    by_why: dict[str, list[str]] = {}
    for number, why in no_manifest.items():
        by_why.setdefault(why, []).append(number)
    notes += [f'{", ".join(who) if len(who) < 4 else _n(len(who), "order")}: {why}' for why, who in by_why.items()]
    added = [po['order_number'] for po in made_pos]
    missed -= set(added)  # one Dash could not make from Grok's file, B-Stock's own list may have made
    if missed and status == OK:
        status = FAILED
    did = [f'{_n(len(added), "order")} added'] if added else []
    if missed:
        did.append(f'{len(missed)} not added' if added else f'{_n(len(missed), "order")} not added')
    if files:
        did.append(f'{_n(len(files), "manifest")} added')
    text = ', '.join(did) or ('No new orders' if status == OK else NOT_CHECKED)
    return {'status': status, 'text': text, 'added': added, 'orders': made_pos, 'manifests': files, 'notes': notes}


def _prep_orders():
    from apps.inventory.models import PurchaseOrder
    from apps.prep_steps.models import PrepRun

    return (
        PurchaseOrder.objects.filter(
            manifest__isnull=False,
            finalized_at__isnull=True,
            ordered_date__gte=timezone.localdate() - timedelta(days=PREP_DAYS),
            status__in=['ordered', 'paid', 'shipped', 'delivered'],
            order_number__iregex=r'^[A-Z0-9]{5}-[A-Z0-9]{3}-[A-Z0-9]{4}$',  # B-Stock's order numbers
        )
        .exclude(pk__in=PrepRun.objects.values('purchase_order_id'))
        .order_by('ordered_date', 'pk')
    )


def step_prep(user) -> dict[str, Any]:
    from apps.prep_steps.services.truck import start_final

    done: list[dict[str, Any]] = []
    notes: list[str] = []
    for order in _prep_orders():
        try:
            run = start_final(order, user=user)
            done.append({'id': order.pk, 'order_number': order.order_number, 'lines': run.lines.count()})
        except Exception as exc:  # noqa: BLE001 - one bad manifest never stops the rest
            logger.exception('daily buying: preprocessing %s', order.order_number)
            notes.append(f'{order.order_number}: {exc}')
    did = [f'{_n(len(done), "truck")} preprocessed'] if done else []
    if notes:
        did.append(f'{len(notes)} failed' if done else f'{_n(len(notes), "truck")} failed')
    return {
        'status': FAILED if notes else OK, 'text': ', '.join(did) or 'Nothing to preprocess', 'orders': done, 'notes': notes,
    }


def step_manifests(user) -> dict[str, Any]:
    from apps.buying.services import live_lots, lot_review, manifest_pull, manifest_requests, pipeline
    from apps.buying.services.buying_settings import get_manifest_pull_max_per_run

    if not current_token():
        return {'status': NEEDS_LOGIN, 'text': NOT_PULLED, 'pulled': 0, 'notes': []}
    why = manifest_requests.paused_reason()
    if why:
        return {'status': FAILED, 'text': NOT_PULLED, 'pulled': 0, 'notes': [why]}
    notes: list[str] = []
    for mp in Marketplace.objects.filter(is_active=True, requires_login=True):
        try:
            read = pipeline.run_discovery(mp.slug)
            notes += [f"{mp.name} lots not read: {x['http_error']}" for x in read['by_marketplace'] if x['http_error']]
        except Exception as exc:  # noqa: BLE001 - the other sellers' manifests still come in
            logger.exception('daily buying: %s search', mp.slug)
            notes.append(f'{mp.name} lots not read: {exc}')
    lot_review.review_live()  # the new lots get their likely close, so the best manifests come first
    wanted = live_lots.lots_to_pull(get_manifest_pull_max_per_run())
    if not wanted and not ManifestRequest.objects.filter(status=ManifestRequest.STATUS_REQUESTED).exists():
        return {'status': OK, 'text': 'No manifests to pull', 'pulled': 0, 'notes': notes}
    kind = ManifestPullJob.KIND_SHORTLIST if wanted else ManifestPullJob.KIND_REQUESTS
    since, ends = timezone.now(), time.monotonic() + PULL_MINUTES * 60
    while True:
        job = manifest_pull.start_job(user=user, background=False, kind=kind, auction_ids=wanted)
        job = manifest_pull.run_job(job.pk, deadline=ends) or job
        # One pull at a time: after another one (a Get manifest tap, or one whose runner died) comes the round's own list.
        own = not wanted or (job.created_at >= since and job.auction_ids[:len(wanted)] == wanted)
        if own or time.monotonic() >= ends:
            break
        if job.status in ManifestPullJob.LIVE_STATUSES:
            time.sleep(PULL_WAIT_SECONDS)
    # What came in meanwhile, whichever pull it was on.
    pulled = Auction.objects.filter(manifest_source=Auction.MANIFEST_SOURCE_AUTO, manifest_pulled_at__gte=since).count()
    trouble = job.error if own else 'Another pull was still at work.'
    left = len(job.auction_ids) - job.done_count if own and job.status in ManifestPullJob.LIVE_STATUSES else 0
    if trouble:
        notes.append(trouble)
    elif left > 0:
        notes.append(f'{_n(left, "manifest")} still to pull; Dash goes on while the login lasts.')
    return {
        'status': FAILED if trouble and not pulled else OK, 'text': f'{_n(pulled, "manifest")} pulled' if pulled else NOT_PULLED,
        'pulled': pulled, 'notes': notes,
    }


def step_lots(user=None) -> dict[str, Any]:
    from apps.buying.services import live_lots, lot_review

    lot_review.load_rates(use_cache=False)  # our sales of the last hour count, and no page waits for this
    did = lot_review.review_live()
    live_lots.clear_cache()
    rows = live_lots.live_lots()['lots']
    short = sum(r['short'] for r in rows)
    return {
        'status': OK, 'text': f'{_n(len(rows), "lot")} reviewed', 'lots': len(rows), 'short': short,
        'notes': [f"{_n(did['failed'], 'manifest')} could not be priced"] if did['failed'] else [],
    }


_RUNNERS = {'orders': step_orders, 'prep': step_prep, 'manifests': step_manifests, 'lots': step_lots}


# ── The run ──────────────────────────────────────────────────────────────────

def running(now=None) -> BuyingRun | None:
    now = now or timezone.now()
    return BuyingRun.objects.filter(finished_at__isnull=True, heartbeat_at__gte=now - STALE_AFTER).first()


def _open(trigger: str, user) -> tuple[BuyingRun, bool]:
    """(the run, is it new). One round at a time; a dead one is left as it is and a new one starts."""
    with transaction.atomic():
        with connections['default'].cursor() as cur:
            cur.execute('SELECT pg_advisory_xact_lock(%s)', [_LOCK])
        live = running()
        if live is not None:
            return live, False
        now = timezone.now()
        return BuyingRun.objects.create(trigger=trigger, started_by=user, started_at=now, heartbeat_at=now), True


@contextmanager
def _pulse(run: BuyingRun) -> Iterator[None]:
    """Says twice a minute that this round is alive: a step can take a quarter hour, and a dyno can stop in the middle of one."""
    done = threading.Event()

    def beat() -> None:
        for _ in range(int(LONGEST.total_seconds() // PULSE_SECONDS)):
            if done.wait(PULSE_SECONDS):
                return
            try:
                BuyingRun.objects.filter(pk=run.pk).update(heartbeat_at=timezone.now())
            except Exception:  # noqa: BLE001 - the next beat tries again
                logger.warning('daily buying: run %s missed a beat', run.pk, exc_info=True)
            finally:
                connections.close_all()

    threading.Thread(target=beat, name=f'buying-pulse-{run.pk}', daemon=True).start()
    try:
        yield
    finally:
        done.set()


def _execute(run: BuyingRun, user) -> BuyingRun:
    with _pulse(run):
        for name in STEPS:
            try:
                result = _RUNNERS[name](user)
            except Exception as exc:  # noqa: BLE001 - a failed step is recorded and the next one still runs
                logger.exception('daily buying: step %s failed', name)
                result = {'status': FAILED, 'text': 'Failed', 'notes': [str(exc)[:300]]}
            run.steps = {**run.steps, name: result}
            run.heartbeat_at = timezone.now()
            run.save(update_fields=['steps', 'heartbeat_at'])
    run.finished_at = timezone.now()
    run.save(update_fields=['finished_at'])
    # His login came while this round ran, after its Orders step found none: it lasts an hour, so it gets its round now.
    if (run.steps.get('orders') or {}).get('status') == NEEDS_LOGIN and current_token() and not is_off():
        login = BStockToken.objects.filter(saved_at__gt=run.started_at).first()
        if login is not None:
            run_now(BuyingRun.TRIGGER_LOGIN, user=login.saved_by)
    return run


def run_now(trigger: str = BuyingRun.TRIGGER_DAILY, *, user=None) -> BuyingRun:
    """Do the whole round here (the Scheduler and the command). Returns a live run untouched."""
    run, new = _open(trigger, user)
    return _execute(run, user) if new else run


def start(trigger: str, *, user=None) -> BuyingRun:
    """Start the round off the request thread (Run now, a login sent)."""
    run, new = _open(trigger, user)
    if new:
        transaction.on_commit(lambda: threading.Thread(
            target=_thread, args=(run.pk, getattr(user, 'pk', None)), name=f'buying-run-{run.pk}', daemon=True,
        ).start())
    return run


def _thread(run_id: int, user_id: int | None) -> None:
    from apps.accounts.models import User

    close_old_connections()
    try:
        run = BuyingRun.objects.get(pk=run_id)
        _execute(run, User.objects.filter(pk=user_id).first() if user_id else None)
    except Exception:  # noqa: BLE001
        logger.exception('daily buying: run %s stopped', run_id)
    finally:
        connections.close_all()


def run_due(now=None) -> str:
    """Hourly Scheduler: the daily round once a day from ``DAILY_HOUR``; other hours only the lots are reviewed."""
    if is_off():
        return f"Lots: {step_lots()['text']}"
    now = timezone.localtime(now or timezone.now())
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today = BuyingRun.objects.filter(trigger=BuyingRun.TRIGGER_DAILY, started_at__gte=day_start)
    ran = today.filter(Q(finished_at__isnull=False) | Q(heartbeat_at__gte=now - STALE_AFTER)).exists()
    if now.hour >= DAILY_HOUR and not ran and today.count() < DAILY_TRIES:
        run = run_now()
        return 'Daily buying: ' + '; '.join(f"{k}: {v.get('text')}" for k, v in run.steps.items())
    return f"Lots: {step_lots()['text']}"


def _settled(note: str) -> bool:
    """A note about an order that has its PO and its manifest by now."""
    from apps.inventory.models import PurchaseOrder

    return PurchaseOrder.objects.filter(order_number=note.split(':')[0], manifest__isnull=False).exists()


def _shown(run: BuyingRun, name: str) -> dict[str, Any]:
    """A step as the page shows it. One that found no login says what the last one with a login did, and when (``at``): an
    order that did not go in stays in sight until it does."""
    step = {'name': name, **run.steps[name]}
    if step['status'] != NEEDS_LOGIN or step['text'] not in (NOT_CHECKED, NOT_PULLED):
        return step
    last = BuyingRun.objects.filter(
        started_at__lt=run.started_at, **{f'steps__{name}__status__in': [OK, FAILED]},
    ).first()
    if last is None:
        return step
    did = last.steps[name]
    notes = [note for note in did['notes'] if not _settled(note)]
    if did['status'] == FAILED and not notes:
        return step
    return {
        **step, 'status': FAILED if did['status'] == FAILED else NEEDS_LOGIN, 'text': did['text'], 'at': last.started_at.isoformat(),
        'orders': did.get('orders', []), 'notes': [*step['notes'], *notes],
    }


def payload() -> dict[str, Any]:
    run = BuyingRun.objects.first()
    paused = bstock_calls.backoff_until()
    return {
        'run': None if run is None else {
            'id': run.pk,
            'trigger': run.trigger,
            'started_at': run.started_at.isoformat(),
            'finished_at': run.finished_at.isoformat() if run.finished_at else None,
            'running': run.finished_at is None and run.heartbeat_at >= timezone.now() - STALE_AFTER,
            'steps': [_shown(run, name) for name in STEPS if name in run.steps],
        },
        'login': token_status().as_dict(),
        'off': is_off(),
        'calls': {'off': bstock_calls.calls_off(), 'paused_until': paused.isoformat() if paused else None},
    }
