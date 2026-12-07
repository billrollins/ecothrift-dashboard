"""Weekly owner rotation (#256): the clock-in pop-up and the managers' card."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsManagerOrAdmin, IsStaff
from apps.accounts.services.staff_customer import left_q
from apps.hr.models import TimeEntry

from .models import RoutineRotation, RoutineRun
from .rotation import board, mark_done, monday_of, turn_owner_id
from .schedule import materialize_routines

User = get_user_model()


def _today_bounds():
    tz = timezone.get_current_timezone()
    today = timezone.localdate()
    start = timezone.make_aware(datetime.combine(today, time.min), tz)
    return today, start, start + timedelta(days=1)


class RotationPromptView(APIView):
    """`GET /api/routines/rotation/prompt/` - today's open rotation runs for me, while I'm clocked in."""

    permission_classes = [IsAuthenticated, IsStaff]

    def get(self, request):
        today, start, end = _today_bounds()
        # Clocked in today; a forgotten punch from another day does not count.
        if not TimeEntry.objects.filter(employee=request.user, clock_out__isnull=True, date=today).exists():
            return Response({'runs': []})
        materialize_routines()
        runs = (
            RoutineRun.objects.filter(
                assigned_to=request.user, status=RoutineRun.STATUS_OPEN,
                routine__rotation__isnull=False, routine__is_active=True,
                due_at__gte=start, due_at__lt=end,
            )
            .select_related('routine')
            .order_by('due_at')
        )
        return Response({'runs': [
            {'id': run.pk, 'title': run.routine.title, 'intro': run.routine.intro} for run in runs
        ]})


class RotationDoneView(APIView):
    """`POST /api/routines/rotation/runs/<id>/done/` - the pop-up's Done tap."""

    permission_classes = [IsAuthenticated, IsStaff]

    def post(self, request, pk):
        run = get_object_or_404(RoutineRun, pk=pk, routine__rotation__isnull=False)
        if run.assigned_to_id != request.user.pk:
            return Response({'detail': 'Not yours.'}, status=403)
        if run.status != RoutineRun.STATUS_OPEN:
            return Response({'detail': 'Already closed.'}, status=400)
        mark_done(run, request.user)
        return Response({'id': run.pk, 'status': run.status})


def _staff_choices():
    rows = (
        User.objects.filter(is_active=True, employee__isnull=False)
        .exclude(left_q())
        .order_by('first_name', 'last_name')
    )
    return [{'id': u.pk, 'name': f'{u.first_name} {u.last_name}'.strip()} for u in rows]


class RotationBoardView(APIView):
    """`GET /api/routines/rotation/` - every rotation: owners by week, Done / Missed per due day.
    `PATCH /api/routines/rotation/<routine_id>/` - {order: [ids]} or {week, user_id} (null user_id clears the swap)."""

    permission_classes = [IsAuthenticated, IsManagerOrAdmin]

    def get(self, request):
        today = timezone.localdate()
        rotations = RoutineRotation.objects.filter(routine__is_active=True).select_related('routine')
        return Response({
            'rotations': [board(rot, today=today) for rot in rotations],
            'staff': _staff_choices(),
        })

    def patch(self, request, routine_id):
        rotation = get_object_or_404(RoutineRotation, routine_id=routine_id)
        today = timezone.localdate()
        valid = {row['id'] for row in _staff_choices()}
        if 'order' in request.data:
            try:
                order = [int(pk) for pk in request.data.get('order') or []]
            except (TypeError, ValueError):
                return Response({'detail': 'Bad list.'}, status=400)
            if len(set(order)) != len(order) or any(pk not in valid for pk in order) or not order:
                return Response({'detail': 'Pick each person once.'}, status=400)
            # Keep this week's owner: the new list starts its count so they still hold this week.
            current = turn_owner_id(rotation, today)
            monday = monday_of(today)
            if current in order:
                rotation.start_week = monday - timedelta(weeks=order.index(current))
            else:
                rotation.start_week = monday
            rotation.order = order
            rotation.save(update_fields=['order', 'start_week', 'updated_at'])
            materialize_routines()
        elif 'week' in request.data:
            try:
                week = monday_of(date.fromisoformat(str(request.data.get('week'))))
            except ValueError:
                return Response({'detail': 'Bad week.'}, status=400)
            if week < monday_of(today):
                return Response({'detail': 'That week is over.'}, status=400)
            user_id = request.data.get('user_id')
            swaps = dict(rotation.swaps or {})
            if user_id in (None, ''):
                swaps.pop(week.isoformat(), None)
            else:
                try:
                    user_id = int(user_id)
                except (TypeError, ValueError):
                    return Response({'detail': 'Bad person.'}, status=400)
                if user_id not in valid:
                    return Response({'detail': 'Bad person.'}, status=400)
                swaps[week.isoformat()] = user_id
            rotation.swaps = swaps
            rotation.save(update_fields=['swaps', 'updated_at'])
            if week == monday_of(today):
                materialize_routines()
        else:
            return Response({'detail': 'Nothing to change.'}, status=400)
        return Response(board(rotation, today=today))
