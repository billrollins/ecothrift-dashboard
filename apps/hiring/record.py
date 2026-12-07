"""A staff member's record for a review (#243, Bill 2026-12-02: "we should see the perf metric and timeclock issues like
call ins, time fixes, late clock in or early clock out").

One answer for a period: the counts (the big numbers in the Review window and the Meeting window's snapshot) and the
rows behind each. Read only, from what Dash already keeps:

- **Call-ins** and **no-shows**: ``hr.CallIn``.
- **Missed, not logged** (#249): a scheduled day with no punch and no ``CallIn``, once the shift has ended (today counts
  only after its last shift ends; future days never). Nobody logged why they weren't there.
- **Late in** / **Left early**: each punch against that day's ``ScheduledShift``, more than ``GRACE`` minutes off. Only
  departments on fixed times count (``hr.fixed_schedule_departments``, Retail by default): the other departments flex,
  so their times are the plan, not a rule (owner 2026-10-21).
- **Time fixes**: every change to their punches after the fact (``hr.TimeEntryChange``: added or edited by a manager,
  deleted, a change request applied, a forgotten clock-out fixed). Approving an entry is not a fix.
- **Hours**: worked (the punches' ``total_hours``) against scheduled.

Store incidents are not here: an ``IncidentReport`` is about the store, not about a person.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from django.utils import timezone

GRACE = 5  # minutes either side of a fixed shift before it counts as late in or left early
FIX_ACTIONS = ('added', 'edited', 'deleted', 'request_applied', 'forgotten_fixed')


def _clock(dt: datetime) -> str:
    local = timezone.localtime(dt)
    return local.strftime('%I:%M %p').lstrip('0')


def _t(t) -> str:
    return datetime.combine(date.today(), t).strftime('%I:%M %p').lstrip('0')


def record(user, start: date, end: date) -> dict:
    from apps.hr.models import CallIn, ScheduledShift, TimeEntry, TimeEntryChange
    from apps.hr.services.schedule import fixed_departments, shift_hours

    fixed = fixed_departments()
    call_ins = [{
        'date': c.shift_date.isoformat(), 'kind': c.kind, 'what': c.get_kind_display(), 'detail': c.shift_text,
        'note': c.reason,
    } for c in CallIn.objects.filter(employee=user, shift_date__gte=start, shift_date__lte=end).order_by('-shift_date')]

    shifts = {}
    scheduled_hours = 0.0
    for s in ScheduledShift.objects.filter(employee=user, date__gte=start, date__lte=end).select_related('department'):
        shifts.setdefault(s.date, []).append(s)
        scheduled_hours += shift_hours(s)
    entries = list(TimeEntry.objects.filter(employee=user, date__gte=start, date__lte=end).order_by('date', 'clock_in'))
    worked = sum(float(e.total_hours or 0) for e in entries)

    call_in_days = {c['date'] for c in call_ins}
    tz = timezone.get_current_timezone()
    now = timezone.now()
    missed = []
    for day, todays in shifts.items():
        if day.isoformat() in call_in_days or any(e.date == day for e in entries):
            continue
        last = max(todays, key=lambda s: s.end_time)
        if timezone.make_aware(datetime.combine(day, last.end_time), tz) > now:
            continue  # not over yet: today before the shift ends, or a future day
        first = min(todays, key=lambda s: s.start_time)
        dept = first.department.name if first.department_id else ''
        missed.append({'date': day.isoformat(), 'what': 'Missed, not logged',
                       'detail': ' '.join(filter(None, [f'{_t(first.start_time)}–{_t(last.end_time)}', dept])),
                       'note': 'No clock-in, no call-in'})
    missed.sort(key=lambda r: r['date'], reverse=True)

    late, early = [], []
    for day, todays in shifts.items():
        punches = [e for e in entries if e.date == day]
        if not punches:
            continue
        shift = min(todays, key=lambda s: s.start_time)
        last = max(todays, key=lambda s: s.end_time)
        if not (shift.department and shift.department.slug in fixed):
            continue  # flexible departments: the times are the plan
        starts = timezone.make_aware(datetime.combine(day, shift.start_time), tz)
        ends = timezone.make_aware(datetime.combine(day, last.end_time), tz)
        first_in = min(p.clock_in for p in punches)
        outs = [p.clock_out for p in punches if p.clock_out]
        minutes_late = int((first_in - starts).total_seconds() // 60)
        if minutes_late > GRACE:
            late.append({'date': day.isoformat(), 'what': f'{minutes_late} min late',
                         'detail': f'In {_clock(first_in)}, shift {_t(shift.start_time)}', 'note': '', 'minutes': minutes_late})
        if outs:
            last_out = max(outs)
            minutes_early = int((ends - last_out).total_seconds() // 60)
            if minutes_early > GRACE:
                early.append({'date': day.isoformat(), 'what': f'{minutes_early} min early',
                              'detail': f'Out {_clock(last_out)}, shift to {_t(last.end_time)}', 'note': '',
                              'minutes': minutes_early})
    late.sort(key=lambda r: r['date'], reverse=True)
    early.sort(key=lambda r: r['date'], reverse=True)

    fixes = [{
        'date': (ch.entry.date if ch.entry_id else timezone.localdate(ch.at)).isoformat(),
        'what': ch.get_action_display(), 'detail': f"by {ch.actor.full_name}" if ch.actor_id else '', 'note': ch.note,
    } for ch in TimeEntryChange.objects.filter(entry__employee=user, action__in=FIX_ACTIONS,
                                               at__date__gte=start, at__date__lte=end)
        .select_related('entry', 'actor').order_by('-at')]

    no_shows = sum(1 for c in call_ins if c['kind'] == CallIn.KIND_NO_SHOW)
    return {
        'start': start.isoformat(), 'end': end.isoformat(), 'fixed_only': sorted(fixed),
        'counts': {
            'call_ins': len(call_ins) - no_shows, 'no_shows': no_shows, 'missed': len(missed), 'late': len(late), 'early': len(early),
            'fixes': len(fixes),
        },
        'hours': {'worked': round(worked, 1), 'scheduled': round(scheduled_hours, 1)},
        'rows': {'call_ins': call_ins, 'missed': missed, 'late': late, 'early': early, 'fixes': fixes},
    }


def period(raw_days, since: date | None = None) -> tuple[date, date]:
    """``days`` back from today (30 by default, 7 to 365), or from ``since`` (their last review, say)."""
    end = timezone.localdate()
    if since:
        return min(since, end), end
    try:
        days = int(raw_days or 30)
    except (TypeError, ValueError):
        days = 30
    days = max(7, min(days, 365))
    return end - timedelta(days=days - 1), end
