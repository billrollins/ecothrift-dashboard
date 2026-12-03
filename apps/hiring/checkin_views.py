"""Check-ins API (Phase 5): People → Check-ins for managers, My check-ins for the employee.

#243: check-ins are private meetings (also 1:1s, PIPs and other meetings). Every manager endpoint answers only for
the owner, the meeting's manager and the people invited (``checkins.can_see``); anyone else gets a 404.
"""
from __future__ import annotations

from datetime import date, time

from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsManagerOrAdmin, IsTeamMember
from apps.core.files import stream_s3
from apps.hiring import checkins as service
from apps.hiring.models import CheckIn


def _person(user) -> dict | None:
    if not user:
        return None
    return {'id': user.pk, 'email': user.email, 'name': (user.full_name or '').strip() or user.email}


def _row(c: CheckIn, *, full: bool = False, director: bool = False) -> dict:
    """``director``: the people running the meeting, who also get the prep notes, the highlights before signing and
    the standard list to pick from. The employee's own view never has them."""
    today = timezone.localdate()
    out = {
        'id': c.pk, 'day': c.day, 'due_date': c.due_date, 'status': c.status, 'status_label': c.get_status_display(),
        'user': _person(c.user), 'manager': _person(c.manager), 'onboarding': c.onboarding_id,
        'due': service.is_due(c, today), 'overdue': service.is_overdue(c, today), 'signed_at': c.signed_at,
        'has_pdf': bool(c.signed_pdf_id), 'skipped_reason': c.skipped_reason, 'started': bool(c.form),
        'kind': c.kind, 'kind_label': c.get_kind_display(), 'label': c.label, 'topic': c.topic,
        'meet_time': c.meet_time.strftime('%H:%M') if c.meet_time else None, 'minutes': c.minutes,
        'location': c.location, 'follow_up_date': c.follow_up_date, 'is_checkin': bool(c.day), 'sent_at': c.sent_at,
        'invitees': [_person(u) for u in c.invitees.all()],
    }
    if full:
        out.update({
            'form': service.form_of(c), 'answers': c.answers or {'questions': {}, 'areas': {}},
            'employee_comments': c.employee_comments, 'close_onboarding': c.close_onboarding,
            'can_close_onboarding': bool(c.onboarding_id) and service.is_last(c),
            'manager_name': c.manager_name, 'employee_name': c.employee_name,
            'current_pay': service.current_pay(c.user) if c.status == CheckIn.STATUS_SCHEDULED else '',
            'current_level': service.current_level(c.user) if c.status == CheckIn.STATUS_SCHEDULED else '',
        })
    if full and (director or c.status == CheckIn.STATUS_DONE):
        out['highlights'] = c.highlights
    if full and director:
        out['prep_notes'] = c.prep_notes
        full_form = service.full_form(c)
        out['standard'] = {'areas': full_form['areas'], 'questions': full_form['questions']}
    return out


def _details(data) -> dict:
    """The meeting's when / where / what / who from a request, parsed (only the keys sent)."""
    out = {}
    for key in ('kind', 'topic', 'location', 'minutes', 'invitees'):
        if key in data:
            out[key] = data.get(key)
    if 'due_date' in data:
        out['due_date'] = _date(data.get('due_date'))
    if 'meet_time' in data:
        out['meet_time'] = _time(data.get('meet_time'))
    if 'follow_up_date' in data:
        out['follow_up_date'] = _date(data.get('follow_up_date'), 'follow_up_date') if data.get('follow_up_date') else None
    if 'user' in data:
        out['user'] = int(data.get('user') or 0)
    return out


def _full(row: CheckIn, viewer) -> dict:
    out = _row(row, full=True, director=True)
    out['clashes'] = service.clashes(row, viewer) if row.status == CheckIn.STATUS_SCHEDULED else []
    return out


def _checkin(pk, viewer=None) -> CheckIn:
    """One meeting, or a 404 for a login that is not its manager, invited, or the owner (never a 403: a meeting
    someone is not in does not exist for them)."""
    row = get_object_or_404(CheckIn.objects.select_related('user', 'manager', 'onboarding')
                            .prefetch_related('invitees'), pk=pk)
    if viewer is not None and not service.can_see(row, viewer):
        raise Http404
    return row


def _time(raw):
    if raw in (None, ''):
        return None
    try:
        return time.fromisoformat(str(raw))
    except ValueError:
        raise ValidationError({'meet_time': 'Use a time like 14:30.'})


def _date(raw, field='due_date'):
    try:
        return date.fromisoformat(str(raw))
    except ValueError:
        raise ValidationError({field: 'Use a date like 2026-12-09.'})


@api_view(['GET'])
@permission_classes([IsManagerOrAdmin])
def checkin_list(request):
    """``?when=due`` (default: coming up within a week, and overdue), ``upcoming``, ``done`` or ``all``."""
    when = request.query_params.get('when') or 'due'
    from django.db.models import Q

    from apps.accounts.services.staff_customer import left_q

    qs = service.visible_to(CheckIn.objects.select_related('user', 'manager').prefetch_related('invitees'),
                            request.user).order_by('due_date', 'id')
    qs = qs.exclude(Q(status=CheckIn.STATUS_SCHEDULED) & left_q('user__'))  # someone who left drops off
    if when in ('due', 'upcoming'):
        qs = qs.filter(status=CheckIn.STATUS_SCHEDULED)
    elif when == 'done':
        qs = qs.exclude(status=CheckIn.STATUS_SCHEDULED).order_by('-due_date', '-id')
    rows = [c for c in qs[:300]]
    if when == 'due':
        rows = [c for c in rows if service.is_due(c)]
    return Response([_row(c) for c in rows])


@api_view(['POST'])
@permission_classes([IsManagerOrAdmin])
def checkin_schedule(request):
    """Check-ins for someone hired before onboarding existed: ``{user, start_date, manager}``."""
    from apps.accounts.models import User

    from apps.accounts.services.staff_customer import left_q

    user = User.objects.filter(pk=request.data.get('user') or 0, is_active=True).exclude(left_q()).first()
    if user is None:
        raise ValidationError({'user': 'Pick the employee.'})
    start = _date(request.data.get('start_date'), 'start_date')
    manager = User.objects.filter(pk=request.data.get('manager') or 0).first() or request.user
    made = service.schedule(user=user, start_date=start, manager=manager)
    return Response([_row(c) for c in made], status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsManagerOrAdmin])
def meeting_create(request):
    """A meeting: ``{user, kind (standard|perf|pip), due_date, meet_time?, minutes?, location?, topic?, invitees?}``.
    The one who makes it is its organizer (its manager), so it is never invisible to them."""
    from apps.accounts.models import User
    from apps.accounts.services.staff_customer import left_q

    user = User.objects.filter(pk=request.data.get('user') or 0, is_active=True).exclude(left_q()).first()
    if user is None:
        raise ValidationError({'user': 'Pick the employee.'})
    row = service.create_meeting(
        user=user, kind=request.data.get('kind') or '', due_date=_date(request.data.get('due_date')),
        meet_time=_time(request.data.get('meet_time')), minutes=request.data.get('minutes') or 30,
        location=request.data.get('location') or '', topic=request.data.get('topic') or '', manager=request.user,
        invitees=request.data.get('invitees') or [])
    return Response(_full(_checkin(row.pk), request.user), status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsManagerOrAdmin])
def meeting_availability(request):
    """``?date=2026-12-09&people=3,7,12[&exclude=<meeting id>]``: each person's shifts and meetings that day. A
    meeting the viewer is not in shows only as Busy."""
    day = _date(request.query_params.get('date'), 'date')
    try:
        ids = [int(i) for i in (request.query_params.get('people') or '').split(',') if i.strip()]
    except ValueError:
        raise ValidationError({'people': 'Ids, comma separated.'})
    exclude = request.query_params.get('exclude')
    return Response(service.availability(day, ids, request.user, exclude=int(exclude) if exclude else None))


@api_view(['GET'])
@permission_classes([IsManagerOrAdmin])
def meeting_next_free(request):
    """``?people=3,7&minutes=30&from=2026-12-09[&at=14:30][&back=1][&exclude=<meeting id>]``: the nearest time after
    (or with ``back``, before) ``at`` that day when everyone is on the schedule and free. ``{date, time}``, or 404."""
    try:
        ids = [int(i) for i in (request.query_params.get('people') or '').split(',') if i.strip()]
    except ValueError:
        raise ValidationError({'people': 'Ids, comma separated.'})
    start = max(_date(request.query_params.get('from') or timezone.localdate().isoformat(), 'from'), timezone.localdate())
    exclude = request.query_params.get('exclude')
    at = request.query_params.get('at') or None
    if at:
        _time(at)
    back = request.query_params.get('back') in ('1', 'true')
    found = service.next_free(ids, request.query_params.get('minutes') or 30, start, from_time=at, back=back,
                              exclude=int(exclude) if exclude else None)
    if found is None:
        text = ('No earlier time when everyone is on the schedule.' if back
                else 'No time when everyone is on the schedule in the next three weeks.')
        return Response({'detail': text}, status=status.HTTP_404_NOT_FOUND)
    return Response(found)


@api_view(['POST'])
@permission_classes([IsManagerOrAdmin])
def meeting_finish(request, pk):
    """Mark a meeting done (no signatures needed; signing is optional)."""
    row = _checkin(pk, request.user)
    if any(k in request.data for k in ('answers', 'employee_comments', 'close_onboarding')):
        service.save(row, answers=request.data.get('answers'), employee_comments=request.data.get('employee_comments'),
                     close_onboarding=request.data.get('close_onboarding'))
    service.finish(row, by=request.user)
    return Response(_full(_checkin(pk), request.user))


@api_view(['POST'])
@permission_classes([IsManagerOrAdmin])
def meeting_follow_up(request, pk):
    """Book the PIP's follow-up meeting on its follow-up date."""
    new = service.book_follow_up(_checkin(pk, request.user), by=request.user)
    return Response(_full(_checkin(new.pk), request.user), status=status.HTTP_201_CREATED)


@api_view(['GET', 'PATCH'])
@permission_classes([IsManagerOrAdmin])
def checkin_detail(request, pk):
    row = _checkin(pk, request.user)
    if request.method == 'PATCH':
        from apps.accounts.models import User

        manager = None
        if request.data.get('manager'):
            manager = User.objects.filter(pk=request.data.get('manager')).first()
        data = request.data
        details = _details(data)
        if details:
            service.set_details(row, details)
        if 'areas_shown' in data or 'questions_shown' in data:
            service.set_shown(row, areas=data.get('areas_shown'), questions=data.get('questions_shown'))
        service.save_notes(row, prep_notes=data.get('prep_notes'), highlights=data.get('highlights'))
        if any(k in data for k in ('answers', 'employee_comments', 'close_onboarding', 'manager')):
            service.save(row, answers=data.get('answers'), employee_comments=data.get('employee_comments'),
                         close_onboarding=data.get('close_onboarding'), manager=manager)
        row = _checkin(pk)
    return Response(_full(row, request.user))


@api_view(['POST'])
@permission_classes([IsManagerOrAdmin])
@parser_classes([JSONParser])
def checkin_sign(request, pk):
    row = _checkin(pk, request.user)
    if any(k in request.data for k in ('answers', 'employee_comments', 'close_onboarding')):
        service.save(row, answers=request.data.get('answers'), employee_comments=request.data.get('employee_comments'),
                     close_onboarding=request.data.get('close_onboarding'))
    forwarded = (request.META.get('HTTP_X_FORWARDED_FOR') or '').split(',')[0].strip()
    service.sign(
        row, manager_name=request.data.get('manager_name') or '', manager_signature=request.data.get('manager_signature') or '',
        employee_name=request.data.get('employee_name') or '',
        employee_signature=request.data.get('employee_signature') or '', acknowledged=request.data.get('acknowledged'),
        by=request.user, ip=forwarded or request.META.get('REMOTE_ADDR'),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
    )
    return Response(_full(_checkin(pk), request.user))


@api_view(['POST'])
@permission_classes([IsManagerOrAdmin])
def checkin_skip(request, pk):
    service.skip(_checkin(pk, request.user), reason=request.data.get('reason') or '', by=request.user)
    return Response(_full(_checkin(pk), request.user))


@api_view(['GET'])
@permission_classes([IsManagerOrAdmin])
def checkin_print(request, pk):
    """A printout for the meeting: ``?copy=staff`` (highlights and goals) or ``full`` (with the prep notes). Only the
    people running it; the employee gets the paper in the meeting."""
    from django.http import HttpResponse

    row = _checkin(pk, request.user)
    copy = 'staff' if request.query_params.get('copy') == 'staff' else 'full'
    response = HttpResponse(service.print_pdf(row, copy), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="meeting-{row.pk}-{copy}.pdf"'
    return response


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def checkin_pdf(request, pk):
    """The signed check-in: the employee it is about, its manager, the people invited and the owner."""
    row = _checkin(pk)
    viewer = request.user
    if row.user_id != viewer.pk and not service.can_see(row, viewer):
        raise Http404
    if not row.signed_pdf_id:
        raise Http404
    return stream_s3(row.signed_pdf, as_attachment=request.query_params.get('download') == '1')


@api_view(['GET'])
@permission_classes([IsTeamMember])
def my_checkins(request):
    """My meetings: the ones about me and the ones I am invited to. The invite before, the summary once done; never
    the prep notes."""
    from django.db.models import Q

    rows = (CheckIn.objects.filter(Q(user=request.user) | Q(invitees=request.user)).distinct()
            .exclude(status=CheckIn.STATUS_SKIPPED).select_related('user', 'manager').prefetch_related('invitees')
            .order_by('due_date', 'meet_time'))
    out = []
    for c in rows:
        row = _row(c, full=c.status == CheckIn.STATUS_DONE)
        # A Standard meeting's agenda is part of the invite (shared before it starts).
        row['agenda'] = ((c.answers or {}).get('questions') or {}).get('agenda', '') if c.kind == CheckIn.KIND_STANDARD else ''
        out.append(row)
    return Response(out)


@api_view(['GET'])
@permission_classes([IsManagerOrAdmin])
def staff_record(request):
    """``?user=<id>&days=30`` or ``&since=last`` (their last Perf or PIP that was done): call-ins, no-shows, late in,
    left early, time fixes and hours for a review (``apps/hiring/record.py``)."""
    from apps.accounts.models import User
    from apps.hiring import record as rec

    user = User.objects.filter(pk=request.query_params.get('user') or 0).first()
    if user is None:
        raise ValidationError({'user': 'Pick the person.'})
    last = (CheckIn.objects.filter(user=user, status=CheckIn.STATUS_DONE, kind__in=(CheckIn.KIND_PERF, CheckIn.KIND_PIP))
            .exclude(pk=request.query_params.get('exclude') or 0).order_by('-signed_at').first())
    last_date = timezone.localdate(last.signed_at) if last and last.signed_at else None
    since = last_date if request.query_params.get('since') == 'last' and last_date else None
    start, end = rec.period(request.query_params.get('days'), since)
    out = rec.record(user, start, end)
    out['last_review'] = last_date.isoformat() if last_date else None
    return Response(out)


@api_view(['POST'])
@permission_classes([IsManagerOrAdmin])
def meeting_send(request, pk):
    """Send the invite: ``{email: bool, text: bool}``. A Dash message always goes."""
    row = _checkin(pk, request.user)
    result = service.send_invite(row, by=request.user, email=bool(request.data.get('email')),
                                 text=bool(request.data.get('text')))
    return Response({'result': result, 'meeting': _full(_checkin(pk), request.user)})
