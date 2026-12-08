"""The Light box loop for one item (Dash Update #264): codes first, then the AI's two questions.

``ask(item)`` is called each time the item gets new evidence (a photo, a code):

1. A code that is on a line of this truck answers at once (a ``code`` try, no AI). The same item is then asked by
   photo alone in the background (a ``blind`` try), so the photo-only match rate is measured on every item.
2. Otherwise an ``ai`` try runs in a thread (the page polls for it): codes looked up on file and outside, the AI
   reads the photos and writes the vector text, candidates are pulled, the AI decides. An unsure answer is decided
   again by the second model.

``verdict(item, ...)`` saves the person's Yes or No (with their own choice) and scores the item: right on the
first try, right after more evidence, or wrong.
"""
from __future__ import annotations

import logging
import threading
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.lightbox.models import LightBoxItem, LightBoxTry
from apps.lightbox.services import ai, candidates as cand, codes as code_svc, photos

logger = logging.getLogger(__name__)

STALE = timedelta(seconds=100)     # a running try older than this has lost its thread
MAX_ROUNDS = 6                     # questions asked for one item on the path the person sees
OUTSIDE_LOOKUPS_PER_TRY = 2


class LightBoxError(ValueError):
    pass


def spawn(fn, *args) -> None:
    """Run ``fn`` in a thread with its own database connection. Tests replace this to run in line."""
    def _go():
        from django.db import connection

        try:
            fn(*args)
        except Exception:  # noqa: BLE001 - a thread never dies loudly
            logger.exception('Light box: background try failed')
        finally:
            connection.close()

    threading.Thread(target=_go, name='lightbox-try', daemon=True).start()


def _after_commit(fn, *args) -> None:
    transaction.on_commit(lambda: spawn(fn, *args))


# --- asking -------------------------------------------------------------------------------------------------------


def _next_seq(item: LightBoxItem) -> int:
    return (item.tries.order_by('-seq').values_list('seq', flat=True).first() or 0) + 1


def _set_pick(item: LightBoxItem, attempt: LightBoxTry, pick_from: str) -> None:
    item.pick_kind, item.pick_row_id, item.pick_product_id = attempt.pick_kind, attempt.pick_row_id, attempt.pick_product_id
    item.pick_title, item.pick_from, item.need = attempt.pick_title, pick_from, attempt.need
    item.rounds = (item.rounds or 0) + 1
    if item.shown_at is None:
        item.shown_at = timezone.now()
        item.first_pick = {'kind': attempt.pick_kind, 'row_id': attempt.pick_row_id,
                           'product_id': attempt.pick_product_id, 'from': pick_from}
    item.save(update_fields=['pick_kind', 'pick_row', 'pick_product', 'pick_title', 'pick_from', 'need', 'rounds',
                             'shown_at', 'first_pick', 'updated_at'])


def running_try(item: LightBoxItem) -> LightBoxTry | None:
    """The question the person is waiting on, if any; a try that lost its thread is closed as failed."""
    attempt = item.tries.exclude(kind=LightBoxTry.KIND_BLIND).order_by('-seq', '-id').first()
    if attempt is None or attempt.status != LightBoxTry.STATUS_RUNNING:
        return None
    if timezone.now() - attempt.created_at > STALE:
        attempt.status, attempt.error = LightBoxTry.STATUS_FAILED, 'It took too long. Try again.'
        attempt.finished_at = timezone.now()
        attempt.save(update_fields=['status', 'error', 'finished_at'])
        return None
    return attempt


def ask(item: LightBoxItem) -> LightBoxTry | None:
    """Ask about the item with the evidence it has now. Returns the try (running, or already answered)."""
    if item.verdict:
        raise LightBoxError('This item is already answered.')
    if running_try(item) is not None:
        return None                       # the answer on its way will be followed by another ask when needed
    if not item.photos and not item.codes:
        raise LightBoxError('Take a photo or scan a code first.')
    if item.rounds >= MAX_ROUNDS:
        raise LightBoxError('Say Yes or No, or start over.')
    lines = cand.order_lines(item.purchase_order_id)
    hits = code_svc.line_hits(lines, item.codes or [])
    if hits:
        line, code = hits[0]
        attempt = item.tries.filter(kind=LightBoxTry.KIND_CODE).order_by('-seq').first()
        shown_already = (attempt is not None and attempt.pick_row_id == line['id']
                         and item.pick_from == LightBoxItem.FROM_CODE)
        if not shown_already:       # a photo added after the code picked the line is not a second question
            shown = [cand.line_candidate(ln, cand.WHY_CODE) for ln, _c in hits[:cand.MAX_CANDIDATES]]
            for n, c in enumerate(shown, start=1):
                c['n'] = n
            attempt = LightBoxTry.objects.create(
                item=item, seq=_next_seq(item), kind=LightBoxTry.KIND_CODE, status=LightBoxTry.STATUS_DONE,
                photo_count=len(item.photos or []), codes=list(item.codes or []),
                lookups=[{'code': code, 'where': 'this truck', 'title': line['title']}], candidates=shown,
                answer={'match': 1, 'confidence': 'high', 'need': '', 'updates': {},
                        'reason': 'The code is on this line.'},
                pick_kind=LightBoxItem.KIND_LINE, pick_row_id=line['id'], pick_title=line['title'][:300],
                confidence='high', prompt_version=ai.PROMPT_VERSION, finished_at=timezone.now())
            _set_pick(item, attempt, LightBoxItem.FROM_CODE)
        if item.photos and not item.tries.filter(kind=LightBoxTry.KIND_BLIND).exists():
            blind = LightBoxTry.objects.create(item=item, seq=_next_seq(item), kind=LightBoxTry.KIND_BLIND,
                                               photo_count=len(item.photos), prompt_version=ai.PROMPT_VERSION)
            _after_commit(run_try, blind.pk)
        return attempt
    if not item.photos:
        raise LightBoxError('That code is not on this truck. Take a photo.')
    attempt = LightBoxTry.objects.create(item=item, seq=_next_seq(item), kind=LightBoxTry.KIND_AI,
                                         photo_count=len(item.photos), codes=list(item.codes or []),
                                         prompt_version=ai.PROMPT_VERSION)
    _after_commit(run_try, attempt.pk)
    return attempt


def _on_file(lines: list[dict], order_id: int, codes: list[str]) -> tuple[list[dict], list[dict], list[int], list[str]]:
    """Where each code is found on file: (what to tell the AI, lines of this truck, products on file, the barcodes
    found nowhere)."""
    told: list[dict] = []
    hit_lines = [ln for ln, _code in code_svc.line_hits(lines, codes)]
    for ln in hit_lines[:3]:
        told.append({'where': 'this truck', 'title': ln['title'], 'brand': ln['brand']})
    product_ids: list[int] = []
    found_codes: set[str] = set()
    for pid, code in code_svc.product_hits(codes)[:4]:
        product_ids.append(pid)
        found_codes.add(code)
    for c in cand.product_candidates([(pid, cand.WHY_CODE, None) for pid in product_ids]):
        told.append({'where': 'catalog', 'title': c['title'], 'brand': c['brand']})
    for row in code_svc.past_line_hits(codes, not_order=order_id):
        found_codes.add(row['code'])
        told.append({'where': 'an earlier truck', 'code': row['code'], 'title': row['title'], 'brand': row['brand']})
        if row['matched_product_id'] and row['matched_product_id'] not in product_ids:
            product_ids.append(row['matched_product_id'])
    unknown = [] if hit_lines else [c for c in codes if c not in found_codes and code_svc.is_barcode(c)]
    return told, hit_lines, product_ids, unknown[:OUTSIDE_LOOKUPS_PER_TRY]


def _outside(codes: list[str]) -> list[dict]:
    """What an outside barcode list calls each code (only the digits are sent)."""
    told = []
    for code in codes:
        found = code_svc.outside_lookup(code)
        if found:
            told.append({'where': 'an outside barcode list', 'code': code, 'title': found['title'],
                         'brand': found['brand'], 'model': found['model']})
    return told


def _outside_start(codes: list[str]):
    """Ask outside while the AI reads the photos. Returns a function that gives the answers (waiting a little)."""
    if not codes:
        return lambda: []
    box: list[dict] = []

    def _go():
        from django.db import connection

        try:
            box.extend(_outside(codes))
        except Exception:  # noqa: BLE001 - an outside list never stops a question
            logger.warning('Light box: outside lookup failed', exc_info=True)
        finally:
            connection.close()

    thread = threading.Thread(target=_go, name='lightbox-outside', daemon=True)
    thread.start()

    def _done() -> list[dict]:
        thread.join(timeout=code_svc.OUTSIDE_TIMEOUT * len(codes) + 1)
        return list(box)

    return _done


def run_try(try_id: int) -> None:
    """The AI path of one try (``ai`` or ``blind``). Saves the answer on the try, and on the item for ``ai``."""
    attempt = LightBoxTry.objects.select_related('item').filter(pk=try_id).first()
    if attempt is None or attempt.status != LightBoxTry.STATUS_RUNNING:
        return
    item = attempt.item
    blind = attempt.kind == LightBoxTry.KIND_BLIND
    calls: list[dict] = []
    try:
        lines = cand.order_lines(item.purchase_order_id)
        images = photos.image_blocks(item)
        if not images:
            raise ai.LightBoxAIError('The photo could not be read. Take it again.')
        scanned = [] if blind else list(attempt.codes or [])
        told, code_lines, code_products, unknown = _on_file(lines, item.purchase_order_id, scanned)
        outside_answers = _outside_start(unknown)

        read_out, record = ai.read(images, codes=scanned, on_file=told)
        calls.append(record)
        told += outside_answers()
        # Bill's first item (12-08) was read as "no item" twice: a read never ends the question while it says anything.
        if not read_out['is_item'] and not (read_out['title'] or read_out['vector_text'] or read_out['codes']
                                            or code_lines or code_products):
            raise ai.LightBoxAIError('Could not read the item. Take another photo or choose the line.')
        read_codes = [c for c in code_svc.clean_list(read_out['codes'])
                      if all(not code_svc.same_code(c, have) for have in scanned)]
        if read_codes:
            # Bill: "ai processes all code found on the item AND runs with those".
            more_told, more_lines, more_products, unknown = _on_file(lines, item.purchase_order_id, read_codes)
            told += more_told
            if not code_lines:
                told += _outside(unknown)
            code_lines += [ln for ln in more_lines if all(ln['id'] != have['id'] for have in code_lines)]
            code_products += [pid for pid in more_products if pid not in code_products]

        query = ' | '.join(p for p in (read_out['vector_text'], read_out['category'], read_out['subcategory']) if p)
        texts = [query] + [' '.join(p for p in (t.get('brand'), t.get('title')) if p).lower()
                           for t in told if t['where'] != 'this truck'][:2]
        shown = cand.build(lines=lines, query_texts=texts,
                           word_query=f"{read_out['brand']} {read_out['title']} {read_out['model']}",
                           code_lines=code_lines, code_products=code_products)

        all_codes = scanned + read_codes
        if shown:
            decision, record = ai.decide(images, read_out=read_out, candidates=shown, codes=all_codes, on_file=told)
            calls.append(record)
            if ai.unsure(decision):
                try:
                    decision, record = ai.decide(images, read_out=read_out, candidates=shown, codes=all_codes,
                                                 on_file=told, check=True)
                    calls.append(record)
                    attempt.escalated = True
                except ai.LightBoxAIError:
                    logger.warning('Light box: the second look failed; keeping the first answer', exc_info=True)
        else:
            decision = {'match': 0, 'confidence': read_out['confidence'], 'need': '', 'updates': {},
                        'reason': 'Nothing on this truck or on file is close to it.'}
        chosen = next((c for c in shown if c['n'] == decision['match']), None)
        attempt.codes_read, attempt.vector_text, attempt.read = read_codes, read_out['vector_text'], read_out
        attempt.lookups, attempt.candidates, attempt.answer = told, shown, decision
        attempt.confidence, attempt.need = decision['confidence'], decision['need'][:120]
        if chosen is None:
            attempt.pick_kind, attempt.pick_title = LightBoxItem.KIND_NONE, read_out['title'][:300]
        elif chosen['kind'] == 'line':
            attempt.pick_kind, attempt.pick_row_id, attempt.pick_title = LightBoxItem.KIND_LINE, chosen['id'], chosen['title'][:300]
        else:
            attempt.pick_kind, attempt.pick_product_id, attempt.pick_title = (
                LightBoxItem.KIND_PRODUCT, chosen['id'], chosen['title'][:300])
        attempt.status = LightBoxTry.STATUS_DONE
    except ai.LightBoxAIError as exc:
        attempt.status, attempt.error = LightBoxTry.STATUS_FAILED, str(exc)[:500]
    except Exception as exc:  # noqa: BLE001 - whatever went wrong, the page must be told
        logger.exception('Light box: try %s failed', try_id)
        attempt.status, attempt.error = LightBoxTry.STATUS_FAILED, 'Something went wrong. Try again.'
        attempt.read = {**(attempt.read or {}), 'error': str(exc)[:300]}
    attempt.calls = calls
    attempt.model = calls[-1]['model'] if calls else ''
    attempt.input_tokens = sum(c['input_tokens'] for c in calls)
    attempt.output_tokens = sum(c['output_tokens'] for c in calls)
    attempt.cost_usd = sum((Decimal(c['cost']) for c in calls), Decimal('0'))
    attempt.ai_ms = sum(c['ms'] for c in calls)
    attempt.finished_at = timezone.now()
    attempt.save()

    with transaction.atomic():
        item = LightBoxItem.objects.select_for_update().get(pk=item.pk)
        item.cost_usd = (item.cost_usd or Decimal('0')) + attempt.cost_usd
        item.save(update_fields=['cost_usd', 'updated_at'])
        if attempt.status != LightBoxTry.STATUS_DONE:
            return
        if blind:
            if item.verdict in (LightBoxItem.VERDICT_YES, LightBoxItem.VERDICT_NO):
                _score_blind(item, attempt)
            return
        if item.verdict:
            return                          # answered while this question was out
        known = [*(attempt.codes or []), *(attempt.codes_read or [])]
        late = len(item.photos or []) > attempt.photo_count or any(c not in known for c in item.codes or [])
        new_codes = [c for c in attempt.codes_read if c not in (item.codes or [])]
        if new_codes:
            item.codes = [*(item.codes or []), *new_codes][:code_svc.MAX_CODES]
            item.save(update_fields=['codes', 'updated_at'])
        if late:
            # A photo or a code arrived while the question was out: ask again with it.
            try:
                if ask(item) is not None:
                    return
            except LightBoxError:
                pass
        _set_pick(item, attempt, LightBoxItem.FROM_AI)


# --- the verdict --------------------------------------------------------------------------------------------------


def same_answer(a: tuple[str, int | None, int | None], b: tuple[str, int | None, int | None], lines: list[dict]) -> bool:
    """Are two answers (kind, line id, product id) the same product? Pure on its inputs, so it is tested alone.

    Two lines are the same when they are one line, share a code, or carry the same product: a truck often lists one
    product on several lines, and any of them is right.
    """
    (ka, ra, pa), (kb, rb, pb) = a, b
    by_id = {ln['id']: ln for ln in lines}
    if ka == LightBoxItem.KIND_NONE or kb == LightBoxItem.KIND_NONE:
        return ka == kb
    if ka == kb == LightBoxItem.KIND_PRODUCT:
        return pa == pb
    if ka == kb == LightBoxItem.KIND_LINE:
        if ra == rb:
            return True
        la, lb = by_id.get(ra), by_id.get(rb)
        if not la or not lb:
            return False
        if la['matched_product_id'] and la['matched_product_id'] == lb['matched_product_id']:
            return True
        if any(code_svc.same_code(x, y) for x in code_svc.line_codes(la) for y in code_svc.line_codes(lb)):
            return True
        return bool(la['title']) and (la['title'], la['brand']) == (lb['title'], lb['brand'])
    line_id, product_id = (ra, pb) if ka == LightBoxItem.KIND_LINE else (rb, pa)
    line = by_id.get(line_id)
    return bool(line and line['matched_product_id'] and line['matched_product_id'] == product_id)


def _answer_of(item: LightBoxItem) -> tuple[str, int | None, int | None]:
    return item.answer_kind, item.answer_row_id, item.answer_product_id


def _score_blind(item: LightBoxItem, blind: LightBoxTry) -> None:
    lines = cand.order_lines(item.purchase_order_id)
    item.blind_right = same_answer((blind.pick_kind, blind.pick_row_id, blind.pick_product_id), _answer_of(item), lines)
    item.save(update_fields=['blind_right', 'updated_at'])


def verdict(item: LightBoxItem, *, yes: bool, answer_kind: str = '', answer_id: int | None = None) -> LightBoxItem:
    """Save Yes (the pick is right) or No (with the right answer: a line, a product, or not on the manifest)."""
    from apps.inventory.models import ProcessingRow, Product

    # V2: the answer can change until Print checks a unit in (a person who said Yes can still choose another line).
    if item.verdict == LightBoxItem.VERDICT_DROPPED or item.inventory_item_id:
        raise LightBoxError('This item is already answered.')
    if not item.pick_kind and yes:
        raise LightBoxError('There is no pick to answer yet.')
    # V2: the person may choose the line before any pick (the AI still thinking, or a failed read): counted wrong.
    lines = cand.order_lines(item.purchase_order_id)
    if yes:
        item.answer_kind, item.answer_row_id, item.answer_product_id = item.pick_kind, item.pick_row_id, item.pick_product_id
        item.answer_title = item.pick_title
    else:
        if answer_kind == LightBoxItem.KIND_LINE:
            row = ProcessingRow.objects.filter(pk=answer_id, purchase_order_id=item.purchase_order_id).values('id', 'title').first()
            if row is None:
                raise LightBoxError('That line is not on this truck.')
            item.answer_kind, item.answer_row_id, item.answer_product_id = answer_kind, row['id'], None
            item.answer_title = (row['title'] or '')[:300]
        elif answer_kind == LightBoxItem.KIND_PRODUCT:
            product = Product.objects.filter(pk=answer_id).values('id', 'title').first()
            if product is None:
                raise LightBoxError('That product is gone.')
            item.answer_kind, item.answer_row_id, item.answer_product_id = answer_kind, None, product['id']
            item.answer_title = (product['title'] or '')[:300]
        elif answer_kind == LightBoxItem.KIND_NONE:
            item.answer_kind, item.answer_row_id, item.answer_product_id, item.answer_title = answer_kind, None, None, ''
        else:
            raise LightBoxError('Pick the right line, or Not on the manifest.')
    pick = (item.pick_kind, item.pick_row_id, item.pick_product_id)
    right = yes or same_answer(pick, _answer_of(item), lines)
    item.verdict = LightBoxItem.VERDICT_YES if yes else LightBoxItem.VERDICT_NO
    item.outcome = (LightBoxItem.OUTCOME_WRONG if not right
                    else LightBoxItem.OUTCOME_FIRST if item.rounds <= 1 else LightBoxItem.OUTCOME_EXTRA)
    last = item.tries.exclude(kind=LightBoxTry.KIND_BLIND).filter(status=LightBoxTry.STATUS_DONE).order_by('-seq').first()
    if last is not None:
        item.in_candidates = any(
            same_answer((c['kind'], c['id'] if c['kind'] == 'line' else None,
                         c['id'] if c['kind'] == 'product' else None), _answer_of(item), lines)
            for c in (last.candidates or [])) if item.answer_kind != LightBoxItem.KIND_NONE else None
    item.finished_at = timezone.now()
    item.seconds = Decimal(str(round((item.finished_at - item.started_at).total_seconds(), 1)))
    item.save()
    blind = item.tries.filter(kind=LightBoxTry.KIND_BLIND, status=LightBoxTry.STATUS_DONE).first()
    if blind is not None:
        _score_blind(item, blind)
    return item


def drop(item: LightBoxItem) -> LightBoxItem:
    """Start over: the item is left out of the results. V2: an answer not printed yet can be started over too; a
    unit already checked in cannot (it has its tag)."""
    if item.verdict != LightBoxItem.VERDICT_DROPPED and not item.inventory_item_id:
        item.verdict, item.outcome, item.finished_at = LightBoxItem.VERDICT_DROPPED, '', timezone.now()
        item.save(update_fields=['verdict', 'outcome', 'finished_at', 'updated_at'])
    return item


# --- what the page shows ------------------------------------------------------------------------------------------


def shown(c: dict) -> dict[str, Any]:
    return {k: c.get(k) for k in ('n', 'kind', 'id', 'row_number', 'title', 'brand', 'model', 'upc', 'retail',
                                  'price', 'left', 'quantity', 'open', 'why')}


def _answer_shown(item: LightBoxItem) -> dict[str, Any] | None:
    """The answer (the pick said Yes to, or the line chosen) as the page draws it, with the line's price."""
    if item.answer_kind == LightBoxItem.KIND_LINE:
        line = next((ln for ln in cand.order_lines(item.purchase_order_id) if ln['id'] == item.answer_row_id), None)
        return shown(cand.line_candidate(line, '')) if line else {'kind': 'line', 'id': item.answer_row_id,
                                                                   'title': item.answer_title}
    if item.answer_kind == LightBoxItem.KIND_PRODUCT:
        found = cand.product_candidates([(item.answer_product_id, '', None)])
        return shown(found[0]) if found else {'kind': 'product', 'id': item.answer_product_id, 'title': item.answer_title}
    if item.answer_kind == LightBoxItem.KIND_NONE:
        return {'kind': LightBoxItem.KIND_NONE, 'title': ''}
    return None


def _steps(attempt: LightBoxTry | None) -> dict[str, Any] | None:
    """What the last question did, for the page's step list: where each code was found, what the AI read, how many
    candidates it weighed, and whether it took a second look."""
    if attempt is None:
        return None
    read = attempt.read or {}
    return {
        'kind': attempt.kind, 'status': attempt.status,
        'lookups': [{k: x.get(k) for k in ('code', 'where', 'title')} for x in attempt.lookups or []][:6],
        'read': {'title': read.get('title', ''), 'brand': read.get('brand', ''),
                 'packaging': read.get('packaging', '')} if read.get('title') else None,
        'codes_read': list(attempt.codes_read or []),
        'candidates': len(attempt.candidates or []),
        'second_look': attempt.escalated,
        'seconds': round(attempt.ai_ms / 1000, 1) if attempt.ai_ms else None,
    }


def item_payload(item: LightBoxItem) -> dict[str, Any]:
    """The item as the page draws it: collecting, thinking, a pick to answer, failed, answered (ready to print),
    printing, printed, print_failed, or done (started over)."""
    from . import printing

    waiting = running_try(item)
    seen = item.tries.exclude(kind=LightBoxTry.KIND_BLIND)
    last = seen.order_by('-seq', '-id').first()
    done = seen.filter(status=LightBoxTry.STATUS_DONE).order_by('-seq', '-id').first()
    failed = last is not None and last.status == LightBoxTry.STATUS_FAILED
    job = item.print_jobs.select_related('station').order_by('-id').first()
    if job is not None and job.status in (job.STATUS_QUEUED, job.STATUS_SENT):
        printing.expire()
        job.refresh_from_db()
    if item.verdict == LightBoxItem.VERDICT_DROPPED:
        state = 'done'
    elif item.verdict and job is not None:
        state = {job.STATUS_PRINTED: 'printed', job.STATUS_FAILED: 'print_failed'}.get(job.status, 'printing')
    elif item.verdict:
        state = 'answered'
    elif waiting is not None:
        state = 'thinking'
    elif item.pick_kind:
        state = 'pick'
    elif failed:
        state = 'failed'
    else:
        state = 'collecting'
    pick = None
    others: list[dict] = []
    if item.pick_kind and done is not None:
        chosen = next((c for c in done.candidates or [] if c.get('n') == (done.answer or {}).get('match')), None)
        pick = {**(shown(chosen) if chosen else {'kind': LightBoxItem.KIND_NONE, 'title': done.pick_title}),
                'from': item.pick_from, 'confidence': done.confidence, 'reason': (done.answer or {}).get('reason', '')}
        others = [shown(c) for c in done.candidates or [] if chosen is None or c.get('n') != chosen.get('n')]
    return {
        'id': item.pk,
        'state': state,
        'photos': [{'url': photos.url(p.get('thumb') or p.get('key')), 'role': p.get('role')} for p in item.photos or []],
        'codes': list(item.codes or []),
        'pick': pick,
        'need': item.need if state == 'pick' else '',
        'others': others,
        'rounds': item.rounds,
        'error': last.error if failed and state in ('failed', 'pick') else '',
        'verdict': item.verdict,
        'outcome': item.outcome,
        'answer': _answer_shown(item) if item.verdict and item.verdict != LightBoxItem.VERDICT_DROPPED else None,
        'unit': _unit(item),
        'job': printing.job_payload(job),
        'steps': _steps(last),
    }


def _unit(item: LightBoxItem) -> dict[str, Any] | None:
    """The unit Print checked in: its SKU and the price on its tag."""
    if not item.inventory_item_id:
        return None
    from apps.inventory.models import Item

    unit = Item.objects.filter(pk=item.inventory_item_id).values('id', 'sku', 'price').first()
    if unit is None:
        return None
    return {'id': unit['id'], 'sku': unit['sku'], 'price': f"{unit['price']:.2f}" if unit['price'] is not None else None}
