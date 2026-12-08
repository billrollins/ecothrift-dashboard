"""The numbers the 100-photo test is for (Dash Update #264): how often the pick was right, how long an item takes,
what an item costs.

Only answered items count (Yes or No). An item is put in one of two groups by what picked the first answer the
person saw: a code that is on the truck, or the AI from the photo. ``photo_alone`` is the background question asked
with the scanned codes hidden, so it covers the barcode items too. Cost per item leaves that background question
out (the station would not ask it); ``cost_total`` is everything the test spent.
"""
from __future__ import annotations

from decimal import Decimal
from statistics import median
from typing import Any

from apps.lightbox.models import LightBoxItem, LightBoxTry
from apps.lightbox.services import photos

GAP_LIMIT = 300      # two answers further apart than this many seconds are not one run of work
RECENT = 40


def _share(part: int, whole: int) -> float | None:
    return round(100 * part / whole, 1) if whole else None


def _group(items: list[LightBoxItem]) -> dict[str, Any]:
    n = len(items)
    first = sum(1 for i in items if i.outcome == LightBoxItem.OUTCOME_FIRST)
    extra = sum(1 for i in items if i.outcome == LightBoxItem.OUTCOME_EXTRA)
    wrong = sum(1 for i in items if i.outcome == LightBoxItem.OUTCOME_WRONG)
    return {'items': n, 'first_try': first, 'after_extra': extra, 'wrong': wrong,
            'first_try_pct': _share(first, n), 'after_extra_pct': _share(extra, n), 'wrong_pct': _share(wrong, n)}


def _mid(values: list[float]) -> float | None:
    return round(float(median(values)), 1) if values else None


def _avg(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def summary(order_id: int) -> dict[str, Any]:
    answered = list(LightBoxItem.objects.filter(
        purchase_order_id=order_id, verdict__in=(LightBoxItem.VERDICT_YES, LightBoxItem.VERDICT_NO),
    ).prefetch_related('tries').order_by('finished_at', 'id'))
    by_code = [i for i in answered if (i.first_pick or {}).get('from') == LightBoxItem.FROM_CODE]
    by_photo = [i for i in answered if (i.first_pick or {}).get('from') != LightBoxItem.FROM_CODE]

    blind = [i for i in answered if i.blind_right is not None]
    # The photo alone, on every item it was asked of: the background question on barcode items, the first answer on
    # the others.
    photo_alone_right = (sum(1 for i in blind if i.blind_right)
                         + sum(1 for i in by_photo if i.outcome == LightBoxItem.OUTCOME_FIRST))
    photo_alone_items = len(blind) + len(by_photo)

    seconds = [float(i.seconds) for i in answered if i.seconds is not None]
    gaps = []
    for before, after in zip(answered, answered[1:]):
        if before.finished_at and after.finished_at and before.created_by_id == after.created_by_id:
            gap = (after.finished_at - before.finished_at).total_seconds()
            if 0 < gap <= GAP_LIMIT:
                gaps.append(gap)
    waits = []
    escalated = needed = 0
    for i in answered:
        seen = [t for t in i.tries.all() if t.kind == LightBoxTry.KIND_AI and t.status == LightBoxTry.STATUS_DONE]
        if seen:
            waits.append(seen[0].ai_ms / 1000)
        escalated += any(t.escalated for t in seen)
        needed += any(t.need for t in seen)
    cost = sum((i.cost_usd or Decimal('0') for i in answered), Decimal('0'))
    # What an item costs at the station: its own questions. The photo-alone question is asked for this test only.
    own_cost = sum((t.cost_usd for i in answered for t in i.tries.all() if t.kind != LightBoxTry.KIND_BLIND),
                   Decimal('0'))
    wrong = [i for i in answered if i.outcome == LightBoxItem.OUTCOME_WRONG]
    on_list = sum(1 for i in wrong if i.in_candidates)
    return {
        'items': len(answered),
        'dropped': LightBoxItem.objects.filter(purchase_order_id=order_id, verdict=LightBoxItem.VERDICT_DROPPED).count(),
        'all': _group(answered),
        'by_code': _group(by_code),
        'by_photo': _group(by_photo),
        'photo_alone': {'items': photo_alone_items, 'right': photo_alone_right,
                        'right_pct': _share(photo_alone_right, photo_alone_items)},
        'not_on_manifest': sum(1 for i in answered if i.answer_kind == LightBoxItem.KIND_NONE),
        'wrong_but_on_the_list': on_list,
        'asked_for_more': needed,
        'second_look': escalated,
        'seconds_median': _mid(seconds),
        'seconds_avg': _avg(seconds),
        'item_to_item_median': _mid(gaps),
        'ai_wait_median': _mid(waits),
        'cost_per_item': str((own_cost / len(answered)).quantize(Decimal('0.0001'))) if answered else None,
        'cost_total': str(cost.quantize(Decimal('0.01'))),
    }


def recent(order_id: int, limit: int = RECENT) -> list[dict[str, Any]]:
    """The latest answered items, newest first, for the list under the numbers."""
    rows = LightBoxItem.objects.filter(
        purchase_order_id=order_id, verdict__in=(LightBoxItem.VERDICT_YES, LightBoxItem.VERDICT_NO),
    ).prefetch_related('tries').order_by('-finished_at', '-id')[:limit]
    out = []
    for i in rows:
        front = next((p for p in i.photos or [] if p.get('role') == photos.ROLE_FRONT), None) or next(iter(i.photos or []), None)
        out.append({
            'id': i.pk,
            'thumb': photos.url((front or {}).get('thumb') or ''),
            'from': (i.first_pick or {}).get('from') or '',
            'pick': i.pick_title if i.pick_kind != LightBoxItem.KIND_NONE else 'Not on the manifest',
            'answer': i.answer_title if i.answer_kind != LightBoxItem.KIND_NONE else 'Not on the manifest',
            'outcome': i.outcome,
            'photo_alone': i.blind_right,
            'seconds': float(i.seconds) if i.seconds is not None else None,
            'cost': str(sum((t.cost_usd for t in i.tries.all() if t.kind != LightBoxTry.KIND_BLIND), Decimal('0'))),
            'photos': len(i.photos or []),
            'codes': len(i.codes or []),
        })
    return out
