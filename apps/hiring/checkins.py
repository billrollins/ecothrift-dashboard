"""Check-ins (Phase 5): 30, 60 and 90 days after the start, met in person, signed by both, read by the employee.

They are made when onboarding starts (``careers.checkin.days``), assigned to the new hire's manager, and appear in
People → Check-ins from a week before they are due. The manager fills the form on a phone or tablet in the meeting;
both sign with a finger on that device; a PDF with an audit trail is kept, and the employee reads it under My
check-ins. Signing the last check-in can close onboarding (anything still open is marked not needed).
"""
from __future__ import annotations

import html
import io
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from datetime import timezone as dt_timezone

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.accounts.services.pay_levels import LABELS, LEVELS
from apps.core.files import save_upload
from apps.hiring.careers import load_setting
from apps.hiring.models import CheckIn, Onboarding, OnboardingTask

SOON_DAYS = 7  # a check-in shows as due this many days ahead


# ── Privacy (#243, Bill 2026-12-02: "Meetings are private and only seen by the staff invited") ──────────────────
# A meeting, its notes and its PDF are seen by: the owner (superuser), its manager and the people invited. The
# employee it is about sees their own through My check-ins. No other manager sees it, whatever their access.

def can_see(row: CheckIn, user) -> bool:
    if user is None or not getattr(user, 'pk', None):
        return False
    if user.is_superuser or row.manager_id == user.pk:
        return True
    return row.invitees.filter(pk=user.pk).exists()


def visible_to(qs, user):
    """Only the meetings this staff login may see (the owner sees them all)."""
    from django.db.models import Q

    if user.is_superuser:
        return qs
    return qs.filter(Q(manager=user) | Q(invitees=user)).distinct()


def set_invitees(row: CheckIn, ids) -> None:
    """The people invited besides the manager: active staff only."""
    from apps.accounts.services.staff_customer import left_q, staff_users

    if ids is None:
        return
    try:
        wanted = {int(i) for i in ids}
    except (TypeError, ValueError):
        raise ValidationError({'invitees': 'Pick people from the list.'})
    wanted -= {row.user_id, row.manager_id}  # never the employee it is about, nor its manager (already in it)
    people = list(staff_users().exclude(left_q()).filter(pk__in=wanted))
    if len(people) != len(wanted):
        raise ValidationError({'invitees': 'Someone picked is not active staff.'})
    row.invitees.set(people)


# ── The three kinds (Bill 2026-12-02): what each meeting is for, in the order it is talked through ─────────────
# PIP: "what is the issue, what is happening, when come back, what are expectations". Perf: "what is going well,
# what can be focused on, any specific". Standard: open, like a calendar meeting.
SECTIONS = {
    CheckIn.KIND_PIP: [
        {'key': 'issue', 'label': 'The issue', 'type': 'long_text'},
        {'key': 'happening', 'label': 'What is happening', 'type': 'long_text'},
        {'key': 'expectations', 'label': 'What we expect', 'type': 'long_text'},
    ],
    CheckIn.KIND_PERF: [
        {'key': 'going_well', 'label': 'What is going well', 'type': 'long_text'},
        {'key': 'focus', 'label': 'What to focus on', 'type': 'long_text'},
        {'key': 'specifics', 'label': 'Anything specific', 'type': 'long_text'},
    ],
    CheckIn.KIND_STANDARD: [
        {'key': 'agenda', 'label': 'Agenda', 'type': 'long_text'},
        {'key': 'notes', 'label': 'Notes', 'type': 'long_text'},
    ],
}
GOAL_KEYS = ('goals', 'focus', 'specifics', 'expectations')  # what goes on their printout as "Your goals"
LENGTHS = (15, 30, 45, 60, 90, 120)


def create_meeting(*, user, kind: str, due_date: date, meet_time=None, minutes: int = 30, location: str = '',
                   topic: str = '', manager=None, invitees=None) -> CheckIn:
    """A Standard, Perf or PIP meeting with one employee (the 30/60/90 check-ins come from onboarding)."""
    if kind not in SECTIONS:
        raise ValidationError({'kind': 'Pick Standard, Perf or PIP.'})
    if due_date < timezone.localdate():
        raise ValidationError({'due_date': 'Pick today or a later day.'})
    with transaction.atomic():
        row = CheckIn.objects.create(user=user, manager=manager, kind=kind, day=0, due_date=due_date,
                                     meet_time=meet_time, minutes=_minutes(minutes),
                                     location=(location or '').strip()[:120], topic=(topic or '').strip()[:160])
        set_invitees(row, invitees or [])
    return row


def _minutes(raw) -> int:
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError({'minutes': 'Pick how long.'})
    if not 5 <= value <= 480:
        raise ValidationError({'minutes': 'Between 5 minutes and 8 hours.'})
    return value


def set_details(row: CheckIn, data) -> CheckIn:
    """When, where, what, who and the kind, until it is done. A new kind brings its own sections."""
    if row.status != CheckIn.STATUS_SCHEDULED:
        raise ValidationError({'detail': 'This meeting is done and can no longer change.'})
    fields = []
    if 'kind' in data and data['kind'] != row.kind:
        if data['kind'] not in SECTIONS:
            raise ValidationError({'kind': 'Pick Standard, Perf or PIP.'})
        row.kind = data['kind']
        row.form = {}  # the new kind's sections; answers to the old ones stay until the next save
        fields += ['kind', 'form']
    for key, size in (('topic', 160), ('location', 120)):
        if key in data:
            setattr(row, key, str(data.get(key) or '').strip()[:size])
            fields.append(key)
    if 'minutes' in data:
        row.minutes = _minutes(data.get('minutes'))
        fields.append('minutes')
    for key in ('due_date', 'follow_up_date'):
        if data.get(key) and data[key] < timezone.localdate():
            raise ValidationError({key: 'Pick today or a later day.'})
    for key, value in (('due_date', data.get('due_date')), ('meet_time', data.get('meet_time')),
                       ('follow_up_date', data.get('follow_up_date'))):
        if key in data:
            setattr(row, key, value)
            fields.append(key)
    if 'user' in data and data['user'] != row.user_id:
        from apps.accounts.models import User
        from apps.accounts.services.staff_customer import left_q

        who = User.objects.filter(pk=data['user'] or 0, is_active=True).exclude(left_q()).first()
        if who is None:
            raise ValidationError({'user': 'Pick who the meeting is with.'})
        row.user = who
        fields.append('user')
    if fields:
        row.save(update_fields=[*fields, 'updated_at'])
    if 'invitees' in data:
        set_invitees(row, data.get('invitees') or [])
    return row


@transaction.atomic
def finish(row: CheckIn, *, by) -> CheckIn:
    """Mark a meeting done, any kind, without signatures (Bill 2026-12-02: signing is optional). The summary goes to
    the employee as when signed; a pay or level review still takes effect."""
    row = CheckIn.objects.select_for_update().get(pk=row.pk)
    if row.status != CheckIn.STATUS_SCHEDULED:
        raise ValidationError({'detail': 'This meeting is already done.'})
    if not row.form:
        row.form = form_of(row)
    if row.form.get('pay_review'):
        problem = _pay_errors((row.answers or {}).get('pay') or {})
        if problem:
            raise ValidationError({'pay': problem})
    row.status = CheckIn.STATUS_DONE
    row.signed_at = timezone.now()
    row.signed_by = by
    row.save(update_fields=['status', 'signed_at', 'signed_by', 'form', 'updated_at'])
    _after_done(row, by=by)
    return row


def book_follow_up(row: CheckIn, *, by) -> CheckIn:
    """The PIP's come-back meeting on its follow-up date: same people, place, time and length."""
    if not row.follow_up_date:
        raise ValidationError({'follow_up_date': 'Set the follow-up date first.'})
    new = create_meeting(user=row.user, kind=CheckIn.KIND_PIP, due_date=row.follow_up_date, meet_time=row.meet_time,
                         minutes=row.minutes, location=row.location, topic=f'{row.label}: follow-up'[:160],
                         manager=row.manager or by, invitees=list(row.invitees.values_list('pk', flat=True)))
    return new


def _span(row: CheckIn):
    """(start, end) as minutes after midnight, or None when no time is set."""
    if not row.meet_time:
        return None
    start = row.meet_time.hour * 60 + row.meet_time.minute
    return start, start + (row.minutes or 30)


def availability(day: date, people_ids, viewer, exclude: int | None = None) -> list[dict]:
    """Free and busy for a day (the scheduling calendar): each person's shifts and meetings. A meeting the viewer is
    not in shows only as "Busy" with its time (no title, kind, people or id)."""
    from django.db.models import Q

    from apps.accounts.models import User
    from apps.hr.models import ScheduledShift

    ids = [int(i) for i in people_ids][:12]
    people = {u.pk: u for u in User.objects.filter(pk__in=ids)}
    meetings = list(CheckIn.objects.filter(due_date=day).exclude(status=CheckIn.STATUS_SKIPPED)
                    .filter(Q(user__in=ids) | Q(manager__in=ids) | Q(invitees__in=ids)).distinct()
                    .prefetch_related('invitees'))
    if exclude:
        meetings = [m for m in meetings if m.pk != exclude]
    shifts = ScheduledShift.objects.filter(date=day, employee__in=ids).select_related('department')
    out = []
    for pk in ids:
        person = people.get(pk)
        if person is None:
            continue
        mine = []
        for m in meetings:
            if pk not in {m.user_id, m.manager_id, *[u.pk for u in m.invitees.all()]}:
                continue
            seen = can_see(m, viewer)
            mine.append({
                'id': m.pk if seen else None, 'title': m.label if seen else 'Busy', 'kind': m.kind if seen else None,
                'start': m.meet_time.strftime('%H:%M') if m.meet_time else None, 'minutes': m.minutes,
            })
        out.append({
            'id': pk, 'name': person.full_name or person.email,
            'shifts': [{'start': f.start_time.strftime('%H:%M'), 'end': f.end_time.strftime('%H:%M'),
                        'label': f.department.name if f.department_id else 'Shift'} for f in shifts if f.employee_id == pk],
            'meetings': mine,
        })
    return out


OPEN_DAY = (8 * 60, 20 * 60)  # someone with no shifts on the schedule (the owner, say) is free 8 AM to 8 PM
SEARCH_DAYS = 21


def next_free(people_ids, minutes: int, start: date, *, now=None, exclude: int | None = None,
              from_time: str | None = None, back: bool = False) -> dict | None:
    """The nearest time when everyone is on the schedule (inside a shift that day) and in no other meeting, on the
    quarter hour, for ``minutes``: after ``from_time`` on ``start`` (or from its start of day), or with ``back``, before
    it (never before now). Someone with no shifts at all in the window counts as free 8 AM to 8 PM. ``{date, time}``
    or None."""
    from django.db.models import Q

    from apps.hr.models import ScheduledShift

    ids = sorted({int(i) for i in people_ids if i})[:12]
    if not ids:
        return None
    minutes = _minutes(minutes)
    now = timezone.localtime(now or timezone.now())
    today = now.date()
    if back:
        days = [start - timedelta(days=k) for k in range((start - today).days + 1)][:SEARCH_DAYS]
    else:
        days = [max(start, today) + timedelta(days=k) for k in range(SEARCH_DAYS)]
    if not days:
        return None
    lo, hi = min(days), max(days)
    shifts = {}
    for f in ScheduledShift.objects.filter(employee__in=ids, date__gte=lo, date__lte=hi):
        shifts.setdefault((f.employee_id, f.date), []).append(
            (f.start_time.hour * 60 + f.start_time.minute, f.end_time.hour * 60 + f.end_time.minute))
    scheduled = {pid for pid, _ in shifts}
    busy = {}
    meetings = (CheckIn.objects.filter(due_date__gte=lo, due_date__lte=hi, status=CheckIn.STATUS_SCHEDULED,
                                       meet_time__isnull=False)
                .filter(Q(user__in=ids) | Q(manager__in=ids) | Q(invitees__in=ids)).distinct()
                .prefetch_related('invitees'))
    for m in meetings:
        if m.pk == exclude:
            continue
        for pid in {m.user_id, m.manager_id, *[u.pk for u in m.invitees.all()]} & set(ids):
            busy.setdefault((pid, m.due_date), []).append(_span(m))
    pivot = None
    if from_time:
        h, mm = (int(x) for x in from_time.split(':'))
        pivot = h * 60 + mm
    soonest = ((now.hour * 60 + now.minute) // 15 + 1) * 15
    for day in days:
        slots = range(6 * 60, 22 * 60 - minutes + 1, 15)
        if back:
            slots = reversed(slots)
        for t in slots:
            if day == today and t < soonest:
                continue
            if day == start and pivot is not None and (t >= pivot if back else t <= pivot):
                continue
            if all(_fits(pid, day, t, minutes, shifts, busy, scheduled) for pid in ids):
                return {'date': day.isoformat(), 'time': f'{t // 60:02d}:{t % 60:02d}'}
    return None


def _fits(pid, day, t, minutes, shifts, busy, scheduled) -> bool:
    windows = shifts.get((pid, day)) if pid in scheduled else [OPEN_DAY]
    if not windows or not any(a <= t and t + minutes <= b for a, b in windows):
        return False
    return not any(a < t + minutes and t < b for a, b in busy.get((pid, day), []))


def clashes(row: CheckIn, viewer) -> list[str]:
    """Who is double-booked at this meeting's time ("Carrie: Busy 2:00 PM")."""
    span = _span(row)
    if span is None:
        return []
    ids = [row.user_id, *([row.manager_id] if row.manager_id else []), *row.invitees.values_list('pk', flat=True)]
    out = []
    for person in availability(row.due_date, ids, viewer, exclude=row.pk):
        for m in person['meetings']:
            if not m['start']:
                continue
            h, mm = (int(x) for x in m['start'].split(':'))
            start = h * 60 + mm
            if start < span[1] and span[0] < start + m['minutes']:
                out.append(f"{person['name']}: {m['title']}")
    return out


def schedule(*, user, start_date: date, manager=None, onboarding: Onboarding | None = None) -> list[CheckIn]:
    """One check-in per day in the careers file, from the start date. Days already scheduled are left alone."""
    have = set(CheckIn.objects.filter(user=user, onboarding=onboarding, day__gt=0).values_list('day', flat=True))
    rows = [
        CheckIn(user=user, manager=manager, onboarding=onboarding, day=day, kind=CheckIn.KIND_PERF,
                due_date=start_date + timedelta(days=day))
        for day in load_setting()['checkin']['days'] if day not in have
    ]
    return CheckIn.objects.bulk_create(rows)


def is_due(row: CheckIn, today: date | None = None) -> bool:
    return row.status == CheckIn.STATUS_SCHEDULED and row.due_date <= (today or timezone.localdate()) + timedelta(
        days=SOON_DAYS)


def is_overdue(row: CheckIn, today: date | None = None) -> bool:
    return row.status == CheckIn.STATUS_SCHEDULED and row.due_date < (today or timezone.localdate())


def is_last(row: CheckIn) -> bool:
    days = CheckIn.objects.filter(user=row.user, onboarding=row.onboarding, day__gt=0).values_list('day', flat=True)
    return row.day == max(days, default=row.day)


def form_of(row: CheckIn) -> dict:
    """The form this check-in uses: its own copy once saved, else today's careers file."""
    if row.form:
        return row.form
    return full_form(row)


def full_form(row: CheckIn) -> dict:
    """The kind's sections (``SECTIONS``) and, for a Perf meeting, the standard areas from the careers file (the same
    list for everyone); the 30/60/90 check-ins add the pay and level review on their days."""
    cfg = load_setting()['checkin']
    form = {k: cfg[k] for k in ('area_ratings', 'employee_statement')}
    form['questions'] = [dict(q) for q in SECTIONS.get(row.kind) or SECTIONS[CheckIn.KIND_STANDARD]]
    form['areas'] = list(cfg['areas']) if row.kind == CheckIn.KIND_PERF else []
    form['pay_review'] = row.day in (cfg.get('pay_review_days') or [])
    form['level_review'] = row.day in (cfg.get('level_review_days') or [])  # "Level after this review"
    return form


PAY_RAISE, PAY_SAME = 'raise', 'no_change'


def set_shown(row: CheckIn, *, areas=None, questions=None) -> CheckIn:
    """The meeting owner picks what shows during and after (#243: "in case we do not want to waste time on Did you
    clock in"). Picks come from the standard list and keep its order."""
    if row.status != CheckIn.STATUS_SCHEDULED:
        raise ValidationError({'detail': 'This meeting is signed (or skipped) and can no longer change.'})
    full = full_form(row)
    form = dict(row.form or full)
    if areas is not None:
        wanted = {str(a) for a in areas}
        form['areas'] = [a for a in full['areas'] if a in wanted]
    if questions is not None:
        wanted = {str(q) for q in questions}
        form['questions'] = [q for q in full['questions'] if q['key'] in wanted]
    row.form = form
    # Answers to a hidden section stay until the next save, so Undo brings them back; nothing shows, prints or
    # signs a section that is not in the form.
    row.save(update_fields=['form', 'updated_at'])
    return row


def save_notes(row: CheckIn, *, prep_notes=None, highlights=None) -> CheckIn:
    """Prep notes (directors only) and highlights (the employee's takeaway), until it is signed."""
    if prep_notes is None and highlights is None:
        return row
    if row.status != CheckIn.STATUS_SCHEDULED:
        raise ValidationError({'detail': 'This meeting is signed (or skipped) and can no longer change.'})
    if prep_notes is not None:
        row.prep_notes = str(prep_notes).strip()[:8000]
    if highlights is not None:
        row.highlights = str(highlights).strip()[:4000]
    row.save(update_fields=['prep_notes', 'highlights', 'updated_at'])
    return row


def current_level(user) -> str:
    """The pay level in Dash today ('' if they have no employee profile)."""
    return getattr(getattr(user, 'employee', None), 'level', '') or ''


def current_pay(user) -> str:
    """The hourly rate in Dash today ('' if none is set)."""
    profile = getattr(user, 'employee', None)
    rate = getattr(profile, 'pay_rate', None)
    return f'{rate:.2f}' if rate else ''


def _clean_pay(raw, current: str) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    decision = str(raw.get('decision') or '')
    if decision not in ('', PAY_RAISE, PAY_SAME):
        raise ValidationError({'pay': 'Pick a raise or no change yet.'})
    new_rate = ''
    if str(raw.get('new_rate') or '').strip():
        try:
            new_rate = f'{Decimal(str(raw.get("new_rate")).strip().lstrip("$")):.2f}'
        except InvalidOperation:
            raise ValidationError({'pay': 'The new rate must be a number, like 16.50.'})
    effective = str(raw.get('effective') or '')[:10]
    if effective:
        try:
            date.fromisoformat(effective)
        except ValueError:
            raise ValidationError({'pay': 'The raise date must look like 2026-11-02.'})
    return {'decision': decision, 'current': current, 'new_rate': new_rate if decision == PAY_RAISE else '',
            'effective': effective if decision == PAY_RAISE else '', 'note': str(raw.get('note') or '').strip()[:1000]}


def _pay_errors(pay: dict) -> str:
    if not pay.get('decision'):
        return 'Decide pay: a raise, or no change yet.'
    if not pay.get('note'):
        return ('Say what the raise is for.' if pay['decision'] == PAY_RAISE
                else 'Say what would earn a raise, so they know what to work on.')
    if pay['decision'] == PAY_RAISE:
        if not pay.get('new_rate') or Decimal(pay['new_rate']) <= Decimal(pay.get('current') or '0'):
            return 'The new rate must be more than today\'s rate.'
        if Decimal(pay['new_rate']) > 100:
            return 'The new rate looks wrong.'
        if not pay.get('effective'):
            return 'Pick the date the raise starts.'
    return ''


def _clean_answers(form: dict, raw, *, current: str = '') -> dict:
    raw = raw if isinstance(raw, dict) else {}
    questions = raw.get('questions') if isinstance(raw.get('questions'), dict) else {}
    areas = raw.get('areas') if isinstance(raw.get('areas'), dict) else {}
    out = {'questions': {}, 'areas': {}}
    for q in form.get('questions', []):
        out['questions'][q['key']] = str(questions.get(q['key']) or '').strip()[:4000]
    for area in form.get('areas', []):
        given = areas.get(area) if isinstance(areas.get(area), dict) else {}
        rating = str(given.get('rating') or '')
        if rating and rating not in form.get('area_ratings', []):
            raise ValidationError({'areas': f'"{rating}" is not one of the ratings for {area}.'})
        out['areas'][area] = {'rating': rating, 'note': str(given.get('note') or '').strip()[:1000]}
    if form.get('pay_review'):
        out['pay'] = _clean_pay(raw.get('pay'), current)
    if form.get('level_review'):
        level = str(raw.get('level') or '').strip().lower()
        if level and level not in LEVELS:
            raise ValidationError({'level': 'Entry, Senior or Manager.'})
        out['level'] = level
    return out


def save(row: CheckIn, *, answers=None, employee_comments=None, close_onboarding=None, manager=None) -> CheckIn:
    """Save the form as it is filled (any time before signing). The first save keeps a copy of the form."""
    if row.status != CheckIn.STATUS_SCHEDULED:
        raise ValidationError({'detail': 'This check-in is signed (or skipped) and can no longer change.'})
    if not row.form:
        row.form = form_of(row)
    if answers is not None:
        row.answers = _clean_answers(row.form, answers, current=current_pay(row.user))
        if row.form.get('level_review'):
            row.answers['level_before'] = current_level(row.user)
    if employee_comments is not None:
        row.employee_comments = str(employee_comments).strip()[:4000]
    if close_onboarding is not None:
        row.close_onboarding = bool(close_onboarding) and is_last(row)
    if manager is not None:
        row.manager = manager
    row.save()
    return row


@transaction.atomic
def sign(row: CheckIn, *, manager_name: str, manager_signature: str, employee_name: str, employee_signature: str,
         acknowledged, by, ip: str | None, user_agent: str) -> CheckIn:
    """Both sign on this device in the meeting. Then it is locked, the PDF is kept, and the employee can read it."""
    from apps.hiring.offers import _signature_png

    row = CheckIn.objects.select_for_update().get(pk=row.pk)
    if row.status != CheckIn.STATUS_SCHEDULED:
        raise ValidationError({'detail': 'This check-in is already signed or skipped.'})
    if not row.form:
        row.form = form_of(row)
    errors = {}
    manager_name = ' '.join((manager_name or '').split())[:160]
    employee_name = ' '.join((employee_name or '').split())[:160]
    if len(manager_name) < 3:
        errors['manager_name'] = "Type the manager's full name."
    if len(employee_name) < 3:
        errors['employee_name'] = "Type the employee's full name."
    if acknowledged not in (True, 'true', '1', 1):
        errors['acknowledged'] = 'The employee ticks the statement.'
    answered = any(v for v in (row.answers.get('questions') or {}).values()) or any(
        a.get('rating') for a in (row.answers.get('areas') or {}).values())
    if not answered:
        errors['answers'] = 'Fill in the check-in before signing.'
    if row.form.get('pay_review'):
        problem = _pay_errors(row.answers.get('pay') or {})
        if problem:
            errors['pay'] = problem
    if errors:
        raise ValidationError(errors)
    try:
        manager_png = _signature_png(manager_signature)
    except ValidationError:
        raise ValidationError({'manager_signature': 'The manager signs in their box.'})
    try:
        employee_png = _signature_png(employee_signature)
    except ValidationError:
        raise ValidationError({'employee_signature': 'The employee signs in their box.'})
    row.manager_name, row.employee_name = manager_name, employee_name
    row.manager_signature = save_upload(ContentFile(manager_png, name='manager.png'), user=by,
                                        key_prefix='hiring/checkins')
    row.employee_signature = save_upload(ContentFile(employee_png, name='employee.png'), user=by,
                                         key_prefix='hiring/checkins')
    row.signed_at, row.signed_by = timezone.now(), by
    row.signer_ip, row.signer_user_agent = ip, (user_agent or '')[:300]
    row.status = CheckIn.STATUS_DONE
    upload = ContentFile(build_pdf(row, manager_png, employee_png), name=f'checkin-{row.kind}-{row.day}-{row.user_id}.pdf')
    upload.content_type = 'application/pdf'
    row.signed_pdf = save_upload(upload, user=by, key_prefix='hiring/checkins')
    row.save()
    _after_done(row, by=by)
    return row


def _after_done(row: CheckIn, *, by) -> None:
    """What a finished meeting changes: a raise, the level, the onboarding checklist and, last, onboarding itself."""
    pay = row.answers.get('pay') or {}
    if row.form.get('pay_review') and pay.get('decision') == PAY_RAISE:
        _apply_raise(row, pay)
    if row.form.get('level_review'):
        _apply_level(row)
    if row.onboarding_id:
        from apps.hiring.onboarding import refresh

        refresh(row.onboarding)  # ticks "N-day check-in" on the checklist
    if row.close_onboarding and row.onboarding_id and row.onboarding.status == Onboarding.STATUS_ACTIVE:
        _close_onboarding(row, by=by)


def _apply_level(row: CheckIn) -> None:
    """The level chosen in the review becomes the employee's level (the 90-day review sets it)."""
    level = (row.answers or {}).get('level')
    profile = getattr(row.user, 'employee', None)
    if profile is None or level not in LEVELS or profile.level == level:
        return
    before = profile.level
    profile.level = level
    profile.save(update_fields=['level'])
    if row.onboarding_id:
        from apps.hiring.onboarding import _event

        _event(row.onboarding, f'Level after the {row.day}-day check-in: {LABELS[level]} (was {LABELS.get(before, before)}).')


def _apply_raise(row: CheckIn, pay: dict) -> None:
    """Dash's hourly rate becomes the new one (QuickBooks, which runs payroll, is changed by hand)."""
    profile = getattr(row.user, 'employee', None)
    if profile is not None:
        profile.pay_rate = Decimal(pay['new_rate'])
        profile.save(update_fields=['pay_rate'])
    if row.onboarding_id:
        from apps.hiring.onboarding import _event

        _event(row.onboarding, f'Raise at the {row.day}-day check-in: ${pay.get("current") or "?"} to '
                               f'${pay["new_rate"]}/hr from {pay["effective"]}. Change it in QuickBooks.')


def _close_onboarding(row: CheckIn, *, by) -> None:
    from apps.hiring.onboarding import _event, refresh

    onboarding = row.onboarding
    now = timezone.now()
    onboarding.tasks.filter(status=OnboardingTask.STATUS_OPEN).update(
        status=OnboardingTask.STATUS_SKIPPED, done_at=now, done_by=by, note=f'Closed by the {row.day}-day check-in')
    refresh(onboarding)
    _event(onboarding, f'Onboarding closed by the {row.day}-day check-in', by=by)


def skip(row: CheckIn, *, reason: str, by) -> CheckIn:
    if row.status != CheckIn.STATUS_SCHEDULED:
        raise ValidationError({'detail': 'Only a check-in coming up can be skipped.'})
    reason = (reason or '').strip()[:300]
    if not reason:
        raise ValidationError({'reason': 'Say why (for example: they left).'})
    row.status, row.skipped_reason = CheckIn.STATUS_SKIPPED, reason
    row.save(update_fields=['status', 'skipped_reason', 'updated_at'])
    if row.onboarding_id:
        from apps.hiring.onboarding import refresh

        refresh(row.onboarding)  # a skipped check-in (with its reason) also ticks the checklist
    return row


# ── The signed PDF ──────────────────────────────────────────────────────────


def _html(row: CheckIn) -> str:
    form, answers = row.form, row.answers
    when = timezone.localtime(row.signed_at)
    parts = [
        f'<h1>{html.escape(row.label)}: {html.escape(row.employee_name)}</h1>',
        f'<p class="date">Due {row.due_date:%B %d, %Y}; met and signed {when:%B %d, %Y at %I:%M %p} (store time). '
        f'Manager: {html.escape(row.manager_name)}.</p>',
    ]
    for q in form.get('questions', []):
        text = (answers.get('questions') or {}).get(q['key']) or '(blank)'
        parts.append(f'<h2>{html.escape(q["label"])}</h2><p>{"<br>".join(html.escape(t) for t in text.splitlines())}</p>')
    if form.get('areas'):
        parts.append('<h2>Areas</h2><ul>')
        for area in form['areas']:
            given = (answers.get('areas') or {}).get(area) or {}
            note = f': {html.escape(given["note"])}' if given.get('note') else ''
            parts.append(f'<li><b>{html.escape(area)}</b>: {html.escape(given.get("rating") or "not rated")}{note}</li>')
        parts.append('</ul>')
    pay = answers.get('pay') or {}
    if form.get('pay_review') and pay.get('decision'):
        parts.append('<h2>Pay review</h2>')
        if pay['decision'] == PAY_RAISE:
            start = date.fromisoformat(pay['effective'])
            parts.append(f'<p><b>Raise:</b> from ${html.escape(pay.get("current") or "?")} to '
                         f'${html.escape(pay["new_rate"])} an hour, starting {start:%B %d, %Y}.</p>')
        else:
            parts.append(f'<p><b>No change yet</b> (${html.escape(pay.get("current") or "?")} an hour).</p>')
        parts.append(f'<p>{"<br>".join(html.escape(t) for t in pay.get("note", "").splitlines())}</p>')
    level = answers.get('level')
    if form.get('level_review') and level in LEVELS:
        was = answers.get('level_before')
        parts.append(f'<h2>Level</h2><p><b>Level after this review:</b> {LABELS[level]}'
                     f'{f" (was {LABELS.get(was, was)})" if was and was != level else ""}.</p>')
    if row.highlights:
        parts.append(f'<h2>Highlights</h2><p>{_lines(row.highlights)}</p>')
    parts.append(f'<h2>The employee\'s comments</h2><p>{html.escape(row.employee_comments or "(none)")}</p>')
    if row.close_onboarding:
        parts.append('<p><b>This check-in closes onboarding.</b></p>')
    return ''.join(parts)


def _lines(text: str) -> str:
    return '<br>'.join(html.escape(t) for t in (text or '').splitlines())


def _goals(row: CheckIn) -> str:
    """The answer to every question about goals (the careers file's ``goals`` question, or any key with "goal")."""
    answers = (row.answers or {}).get('questions') or {}
    out = []
    for q in form_of(row).get('questions', []):
        if q['key'] in GOAL_KEYS and (answers.get(q['key']) or '').strip():
            out.append(answers[q['key']])
    if row.kind == CheckIn.KIND_PIP and row.follow_up_date:
        out.append(f'We meet again on {row.follow_up_date:%A, %B %d}.')
    return '\n'.join(out)


def print_html(row: CheckIn, copy: str) -> str:
    """A printout for the meeting (#243). ``staff``: the employee's copy, highlights and goals only. ``full``: the
    directors' copy, with the prep notes and everything filled in so far. Neither is the signed record."""
    when = f'{row.due_date:%A, %B %d, %Y}' + (f' at {row.meet_time:%I:%M %p}'.replace(' 0', ' ') if row.meet_time else '')
    if row.location:
        when += f', {row.location}'
    who = ', '.join(n for n in [row.manager.full_name if row.manager_id else ''] +
                    [u.full_name or u.email for u in row.invitees.all()] if n)
    name = row.user.full_name or row.user.email
    parts = [f'<h1>{html.escape(row.label)}: {html.escape(name)}</h1>',
             f'<p class="date">{html.escape(when)}{f". With {html.escape(who)}" if who else ""}.</p>']
    if copy == 'staff':
        parts.append(f'<h2>Highlights</h2><p>{_lines(row.highlights) or "&nbsp;"}</p>')
        parts.append(f'<h2>Your goals</h2><p>{_lines(_goals(row)) or "&nbsp;"}</p>')
        return ''.join(parts)
    if row.topic:
        parts.append(f'<p><b>Topic:</b> {html.escape(row.topic)}</p>')
    parts.append(f'<h2>Prep notes (not for the employee)</h2><p>{_lines(row.prep_notes) or "(none)"}</p>')
    if row.highlights:
        parts.append(f'<h2>Highlights</h2><p>{_lines(row.highlights)}</p>')
    form, answers = form_of(row), row.answers or {}
    for q in form.get('questions', []):
        text = (answers.get('questions') or {}).get(q['key']) or ''
        parts.append(f'<h2>{html.escape(q["label"])}</h2><p>{_lines(text) or "&nbsp;"}</p>')
    if form.get('areas'):
        ratings = ' / '.join(form.get('area_ratings') or [])
        parts.append(f'<h2>Areas</h2><p class="small">{html.escape(ratings)}</p><ul>')
        for area in form['areas']:
            given = (answers.get('areas') or {}).get(area) or {}
            note = f': {html.escape(given["note"])}' if given.get('note') else ''
            parts.append(f'<li><b>{html.escape(area)}</b>: {html.escape(given.get("rating") or "")}{note}</li>')
        parts.append('</ul>')
    return ''.join(parts)


def print_pdf(row: CheckIn, copy: str) -> bytes:
    import pymupdf

    from apps.hiring.offers import _CSS

    margin = 54
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    story = pymupdf.Story(html=print_html(row, copy), user_css=_CSS)
    mediabox = pymupdf.Rect(0, 0, 612, 792)
    more = True
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(mediabox + (margin, margin, -margin, -margin))
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()


def build_pdf(row: CheckIn, manager_png: bytes, employee_png: bytes) -> bytes:
    import pymupdf

    from apps.hiring.offers import _CSS, audit_rows

    margin = 54
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    story = pymupdf.Story(html=_html(row), user_css=_CSS)
    mediabox = pymupdf.Rect(0, 0, 612, 792)
    more = True
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(mediabox + (margin, margin, -margin, -margin))
        story.draw(device)
        writer.end_page()
    writer.close()
    doc = pymupdf.open('pdf', buffer.getvalue())
    try:
        page = doc.new_page(width=612, height=792)
        statement = (row.form or {}).get('employee_statement') or ''
        top = f'<h2>Signatures</h2><p>[X] {html.escape(statement)}</p>'
        box = pymupdf.Rect(margin, margin, 612 - margin, 300)
        spare, _ = page.insert_htmlbox(box, top, css=_CSS)
        y = box.y1 - max(spare, 0) + 8
        for label, name, png in (('Manager', row.manager_name, manager_png), ('Employee', row.employee_name, employee_png)):
            page.insert_image(pymupdf.Rect(margin, y, margin + 240, y + 72), stream=png, keep_proportion=True)
            y += 76
            page.draw_line(pymupdf.Point(margin, y), pymupdf.Point(margin + 240, y), color=(0.4, 0.4, 0.4), width=0.6)
            page.insert_htmlbox(pymupdf.Rect(margin, y + 2, 612 - margin, y + 22),
                                f'<p class="small">{label}: {html.escape(name)}</p>', css=_CSS)
            y += 30
        audit = [
            ('Meeting', f'#{row.pk}, {row.label}, due {row.due_date:%B %d, %Y}'),
            ('Signed in Dash by', (row.signed_by.email if row.signed_by_id else 'unknown') + ' (both signed on this device)'),
            ('Signed (UTC)', row.signed_at.astimezone(dt_timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')),
            ('IP address', row.signer_ip or 'unknown'),
            ('Device', row.signer_user_agent or 'unknown'),
        ]
        page.insert_htmlbox(pymupdf.Rect(margin, y + 10, 612 - margin, 792 - margin),
                            f'<h2>Signing audit trail</h2>{audit_rows(audit)}', css=_CSS)
        doc.subset_fonts()
        return doc.tobytes(garbage=3, deflate=True)
    finally:
        doc.close()


# ── Send the invite (Bill 2026-12-03: "alert in Dash (always), send email (optional) with a meeting invite too, send
# text (optional)") ──────────────────────────────────────────────────────────────────────────────────────────────

def _when_text(row: CheckIn) -> str:
    day = f'{row.due_date:%A, %B} {row.due_date.day}'
    if not row.meet_time:
        return day
    t = datetime_for(row)
    end = t + timedelta(minutes=row.minutes or 30)
    clock = lambda d: d.strftime('%I:%M %p').lstrip('0').replace(':00', '')  # noqa: E731
    return f'{day}, {clock(t)} to {clock(end)}'


def datetime_for(row: CheckIn):
    from datetime import datetime

    return timezone.make_aware(datetime.combine(row.due_date, row.meet_time), timezone.get_current_timezone())


def meeting_ics(row: CheckIn) -> bytes | None:
    """A calendar invite for the email (one event; the same UID each time it is sent again)."""
    if not row.meet_time:
        return None
    start = datetime_for(row)
    end = start + timedelta(minutes=row.minutes or 30)

    def stamp(dt):
        return dt.astimezone(dt_timezone.utc).strftime('%Y%m%dT%H%M%SZ')

    def clean(text):
        return (text or '').replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')

    organizer = row.manager.full_name if row.manager_id else 'Eco-Thrift'
    lines = [
        'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Eco-Thrift//Meetings//EN', 'METHOD:PUBLISH', 'BEGIN:VEVENT',
        f'UID:meeting-{row.pk}@ecothrift.us', f'SEQUENCE:{int(timezone.now().timestamp())}',
        f'DTSTAMP:{stamp(timezone.now())}', f'DTSTART:{stamp(start)}', f'DTEND:{stamp(end)}',
        f'SUMMARY:{clean(f"{row.label} with {organizer}")}', f'LOCATION:{clean(row.location or "Eco-Thrift")}',
        'STATUS:CONFIRMED', 'END:VEVENT', 'END:VCALENDAR',
    ]
    return ('\r\n'.join(lines) + '\r\n').encode('utf-8')


def send_invite(row: CheckIn, *, by, email: bool = False, text: bool = False) -> dict:
    """The invite to everyone in it but the sender: a Dash message always (a private thread, the two of them only),
    an email with the calendar file and a text when asked. Never fails the meeting; says what went where."""
    from apps.accounts.services import staff_messages
    from apps.hiring import emails
    from apps.texting.service import send_staff_text

    if row.status != CheckIn.STATUS_SCHEDULED:
        raise ValidationError({'detail': 'This meeting is done; there is nothing to send.'})
    organizer = row.manager.full_name if row.manager_id else (by.full_name or 'your manager')
    people = [row.user, *row.invitees.all()]
    if row.manager_id and row.manager_id != by.pk:
        people.append(row.manager)
    people = [p for i, p in enumerate(people) if p.pk != by.pk and p.pk not in {q.pk for q in people[:i]}]
    when = _when_text(row)
    where = f' · {row.location}' if row.location else ''
    out = {'alerts': 0, 'emails': 0, 'texts': 0, 'texts_held': 0, 'no_email': [], 'no_phone': []}
    attachment = meeting_ics(row) if email else None
    for person in people:
        about_them = person.pk == row.user_id
        link = '/check-ins' if about_them else f'/people/checkins?id={row.pk}'
        lines = [f'{row.label}', f'{when}{where}', f'With {organizer}' + (
            '' if about_them else f' and {row.user.full_name}'), f'Open it in Dash: {link}']
        body = '\n'.join(lines)
        try:
            staff_messages.start_thread(by, subject=f'Meeting: {when}', body=body, to_user=person, system=True)
            out['alerts'] += 1
        except Exception:  # noqa: BLE001 - one person's notice never stops the rest
            pass
        if email:
            if person.email and emails.send(
                    to=person.email, subject=f'Meeting: {row.label}, {when}',
                    body=f'Hi {person.first_name or person.full_name},\n\n{body.replace("Open it in Dash: ", "In Dash: https://dash.ecothrift.us")}\n',
                    attachments=[('meeting.ics', attachment, 'text/calendar')] if attachment else None):
                out['emails'] += 1
            elif not person.email:
                out['no_email'].append(person.full_name)
        if text:
            phone = getattr(person, 'phone', '') or ''
            if not phone:
                out['no_phone'].append(person.full_name)
            else:
                msg = send_staff_text(phone=phone, key='meeting_invite', ref=f'meeting:{row.pk}', by=by,
                                      body=f'Eco-Thrift: {row.label} with {organizer}, {when}{where}.')
                if msg.status == 'sent':
                    out['texts'] += 1
                else:
                    out['texts_held'] += 1
    row.sent_at = timezone.now()
    row.save(update_fields=['sent_at', 'updated_at'])
    return out
