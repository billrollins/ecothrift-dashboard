"""Home > Calendar: my two weeks in one place (when I work, store events, the meetings I am in).

- Working: my shifts on the Schedule (``schedule.my_week``).
- Store events: dated store hours (closed days, holiday hours; Website > Store hours) and dated sales and events
  (Website > Announcements: promotion, event, holiday; templates and drafts left out).
- Meetings: the ones about me, that I run, or that I am invited to (cancelled ones left out). Private: never anyone
  else's. ``can_open`` says whether I may open its Meeting window (managers in it); everyone else opens My meetings.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from django.db.models import Q
from django.utils import timezone

from . import schedule

DAYS = 14


def _clock(raw: str) -> str:
    try:
        return schedule.clock_text(time.fromisoformat(raw))
    except (TypeError, ValueError):
        return raw or ''


def _store_events(start: date, end: date) -> list[dict]:
    from apps.webstore.models import Announcement, StoreHoursOverride

    out = []
    linked = set()
    for row in StoreHoursOverride.objects.filter(is_active=True, date_start__lte=end, date_end__gte=start):
        linked.add(row.pk)
        out.append({
            'id': f'hours-{row.pk}', 'kind': 'closed' if row.closed else 'hours', 'title': row.label,
            'start': row.date_start.isoformat(), 'end': row.date_end.isoformat(),
            'text': 'Closed' if row.closed else f'Open {_clock(row.open)}-{_clock(row.close)}', 'note': row.note,
        })
    kinds = (Announcement.KIND_PROMOTION, Announcement.KIND_EVENT, Announcement.KIND_HOLIDAY)
    tz = timezone.get_current_timezone()
    rows = (Announcement.objects.filter(is_active=True, is_template=False, kind__in=kinds, starts_at__isnull=False)
            .filter(starts_at__lt=datetime.combine(end + timedelta(days=1), time.min, tzinfo=tz)))
    for row in rows:
        first = timezone.localdate(row.starts_at)
        last = timezone.localdate(row.ends_at) if row.ends_at else first
        if last < start or (row.linked_hours_override_id in linked):
            continue
        out.append({
            'id': f'announcement-{row.pk}', 'kind': 'sale' if row.kind == Announcement.KIND_PROMOTION else 'event',
            'title': row.title, 'start': first.isoformat(), 'end': last.isoformat(), 'text': '', 'note': '',
        })
    return sorted(out, key=lambda e: (e['start'], e['title']))


def _meetings(user, start: date, end: date) -> list[dict]:
    from apps.hiring.checkins import can_see
    from apps.hiring.models import CheckIn

    manager = user.is_superuser or getattr(user, 'role', '') in ('Manager', 'Admin')
    rows = (CheckIn.objects.filter(Q(user=user) | Q(manager=user) | Q(invitees=user)).distinct()
            .filter(due_date__gte=start, due_date__lte=end).exclude(status=CheckIn.STATUS_SKIPPED)
            .select_related('user', 'manager').order_by('due_date', 'meet_time'))
    out = []
    for c in rows:
        about_me = c.user_id == user.pk
        other = c.manager if about_me else c.user
        end_text = ''
        if c.meet_time:
            stop = (datetime.combine(c.due_date, c.meet_time) + timedelta(minutes=c.minutes or 30)).time()
            end_text = schedule.clock_text(stop)
        out.append({
            'id': c.pk, 'date': c.due_date.isoformat(), 'kind': c.kind, 'title': c.label,
            'time': c.meet_time.strftime('%H:%M') if c.meet_time else None,
            'text': f'{schedule.clock_text(c.meet_time)}-{end_text}' if c.meet_time else 'Time not set',
            'with': other.full_name if other else '', 'location': c.location or '', 'status': c.status,
            'can_open': bool(manager and can_see(c, user)),
        })
    return out


def my_calendar(user, start: date | None = None) -> dict:
    start = schedule.week_start(start)
    end = start + timedelta(days=DAYS - 1)
    return {
        'start': start.isoformat(), 'end': end.isoformat(), 'today': timezone.localdate().isoformat(),
        'shifts': schedule.my_week(user, start)['shifts'],
        'events': _store_events(start, end),
        'meetings': _meetings(user, start, end),
    }
