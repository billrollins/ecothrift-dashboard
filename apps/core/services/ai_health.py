"""AI jobs that keep failing, for the Owner page's Needs you (Dash Updates #325).

On 2026-12-16 Meta dropped a model and every job on it failed for a day and a half, with nothing to show for it but
a red line on one screen. A job counts as failing when its last ``STREAK`` calls or more, on the model it runs on
now, all failed. Read from ``AIUsage`` each time: the row goes away by itself once a call works or the job is moved
to another model.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from django.utils import timezone

STREAK = 3
DAYS = 3
LOOK_BACK = 200                         # rows read per job; a longer streak shows as this many
NOT_JOBS = ('settings_ai_test', 'ai_refresh_triage')   # a person trying a model; the refresh asks several anyway


def _why(error: str) -> str:
    low = (error or '').lower()
    if 'model_not_found' in low or '404' in low:
        return 'the provider no longer offers the model'
    if '401' in low or '403' in low or 'api_key' in low or 'authentication' in low:
        return 'the key was refused or is missing'
    if '429' in low or 'credit' in low or 'quota' in low:
        return 'over the limit or out of credit'
    return (error or 'no reason given').strip().split('\n')[0][:120]


def failing_jobs(now: datetime | None = None) -> list[dict[str, Any]]:
    """Each failing job: ``{job, label, model, count, why, since}``, the longest streak first."""
    from apps.core.ai_config import resolve
    from apps.core.models import AiAction, AIUsage

    since = (now or timezone.now()) - timedelta(days=DAYS)
    recent = AIUsage.objects.filter(created_at__gte=since).exclude(source__in=NOT_JOBS)
    jobs = {(p, '' if p else s) for p, s in
            recent.filter(success=False).order_by().values_list('purpose', 'source').distinct()}
    labels = dict(AiAction.objects.filter(purpose__in=[p for p, _ in jobs if p]).values_list('purpose', 'label'))
    out = []
    for purpose, source in jobs:
        # A failure logged with no purpose is still the same job as later calls from that source that carry one,
        # so a success under either ends the streak (the 12-17 Spark failures stayed up after Ember worked).
        rows = recent.filter(purpose=purpose) if purpose else recent.filter(source=source)
        # A model picked in Settings > AI is the one to judge; with none picked, the code's own choice runs.
        now_on = resolve(purpose) if purpose in labels else {}
        current = now_on.get('model') if now_on.get('model_from') in ('action', 'tier') else ''
        streak = []
        for row in rows.order_by('-id').values('success', 'model', 'error', 'created_at')[:LOOK_BACK]:
            if row['success']:
                break
            if not current or not row['model'] or row['model'] == current:
                streak.append(row)
        if len(streak) >= STREAK:
            out.append({'job': purpose or source, 'label': labels.get(purpose) or purpose or source,
                        'model': streak[0]['model'], 'count': len(streak), 'why': _why(streak[0]['error']),
                        'since': streak[-1]['created_at']})
    return sorted(out, key=lambda j: -j['count'])
