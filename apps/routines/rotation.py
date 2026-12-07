"""Weekly owner rotation for a routine (#256): one person a week, in turn, with per-week swaps."""
from __future__ import annotations

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.accounts.services.staff_customer import left_q

from .models import Routine, RoutineRotation, RoutineRun

User = get_user_model()


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def rotation_for(routine: Routine) -> RoutineRotation | None:
    try:
        return routine.rotation
    except RoutineRotation.DoesNotExist:
        return None


def owner_id_for_week(rotation: RoutineRotation, day: date) -> int | None:
    """The user id who owns the week holding `day`: a swap first, else the next one in turn."""
    swapped = (rotation.swaps or {}).get(monday_of(day).isoformat())
    if swapped:
        return int(swapped)
    return turn_owner_id(rotation, day)


def turn_owner_id(rotation: RoutineRotation, day: date) -> int | None:
    """Whose turn the week holding `day` is by the list alone (swaps aside)."""
    monday = monday_of(day)
    order = [int(pk) for pk in (rotation.order or []) if pk]
    if not order:
        return None
    weeks = (monday - monday_of(rotation.start_week)).days // 7
    began = rotation.routine.created_at
    if began and monday < monday_of(timezone.localtime(began).date()):
        return None  # before the rotation existed
    return order[weeks % len(order)]


def week_owner(rotation: RoutineRotation, day: date):
    """The owner as an active staff user, or None."""
    pk = owner_id_for_week(rotation, day)
    if not pk:
        return None
    return User.objects.filter(pk=pk, is_active=True).exclude(left_q()).first()


def drop_other_owners(routine: Routine, key: str, owner_id: int | None) -> None:
    """A swap after the day's run was made: the old owner's untouched open run goes away."""
    stale = RoutineRun.objects.filter(
        routine=routine, period_key=key, status=RoutineRun.STATUS_OPEN, submission__isnull=True,
    )
    if owner_id:
        stale = stale.exclude(assigned_to_id=owner_id)
    stale.delete()


def mark_done(run: RoutineRun, user, *, now=None) -> RoutineRun:
    """The pop-up's Done tap: the run is done, by this person, now."""
    now = now or timezone.now()
    run.status = RoutineRun.STATUS_DONE
    run.completed_at = now
    run.completed_by = user
    generated = dict(run.generated or {})
    generated['quick_done'] = True
    run.generated = generated
    run.save(update_fields=['status', 'completed_at', 'completed_by', 'generated'])
    from .command_center import resolve_nudges_for_run

    resolve_nudges_for_run(run, now=now)
    return run


def _name(user) -> str:
    if not user:
        return ''
    return (f'{user.first_name} {user.last_name[:1]}'.strip() + ('.' if user.last_name else '')).strip()


def board(rotation: RoutineRotation, *, today: date, weeks_back: int = 1, weeks_ahead: int = 2) -> dict:
    """The manager card: each week's owner and how each due day went."""
    from .schedule import period_key_for, should_run_on

    routine = rotation.routine
    this_monday = monday_of(today)
    mondays = [this_monday + timedelta(weeks=n) for n in range(-weeks_back, weeks_ahead + 1)]
    ids = {pk for pk in (rotation.order or [])} | {int(v) for v in (rotation.swaps or {}).values() if v}
    users = {u.pk: u for u in User.objects.filter(pk__in=ids)}
    days_by_week = {}
    keys = []
    for monday in mondays:
        days = [monday + timedelta(days=n) for n in range(7) if should_run_on(routine, monday + timedelta(days=n))]
        days_by_week[monday] = days
        keys += [period_key_for(routine, d) for d in days]
    runs = {}
    for run in RoutineRun.objects.filter(routine=routine, period_key__in=keys).select_related('completed_by'):
        current = runs.get(run.period_key)
        if current is None or run.status == RoutineRun.STATUS_DONE:
            runs[run.period_key] = run
    rows = []
    for monday in mondays:
        owner_id = owner_id_for_week(rotation, monday)
        day_rows = []
        for day in days_by_week[monday]:
            run = runs.get(period_key_for(routine, day))
            if run is not None:
                status = run.status
            elif day < today:
                status = 'none'
            else:
                status = 'upcoming'
            day_rows.append({
                'date': day.isoformat(),
                'status': status,
                'run_id': run.pk if run else None,
                'done_at': run.completed_at.isoformat() if run and run.completed_at else None,
                'done_by': _name(run.completed_by) if run and run.completed_by_id else '',
            })
        rows.append({
            'week': monday.isoformat(),
            'owner_id': owner_id,
            'owner_name': _name(users.get(owner_id)),
            'swapped': monday.isoformat() in (rotation.swaps or {}),
            'is_current': monday == this_monday,
            'days': day_rows,
        })
    return {
        'routine_id': routine.pk,
        'title': routine.title,
        'start_week': rotation.start_week.isoformat(),
        'order': [{'id': pk, 'name': f'{users[pk].first_name} {users[pk].last_name}'.strip()} for pk in rotation.order or [] if pk in users],
        'weeks': rows,
    }
