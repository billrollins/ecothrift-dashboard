from datetime import date
from zoneinfo import ZoneInfo
from django.db.models import Sum, Q, DecimalField, Count
from django.db.models.functions import Coalesce
from django.utils import timezone
from decimal import Decimal
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.accounts.permissions import IsManagerOrAdmin, IsStaff, IsEmployee, IsSuperAdmin
from apps.accounts.services.access import manager_or, owner_or
from apps.core.local_dates import local_day
from apps.hr.services.departments import (
    HARD_FIELDS,
    build_department_summary,
    department_dependencies,
    strip_department_from_routines,
    sync_program_department_slug,
)
from .models import (
    Department, TimeEntry, TimeEntryChange, TimeEntryModificationRequest, Shift, ShiftAssignment,
)
from .serializers import (
    DepartmentSerializer, TimeEntrySerializer, TimeEntrySummarySerializer,
    TimeEntryModificationRequestSerializer,
    WeeklyHoursStatusSerializer, PayrollEmployeeRowSerializer,
    PayrollPeriodSerializer, MyPayPeriodSerializer, TimeEntryRosterSerializer,
    ShiftSerializer, ShiftAssignmentSerializer,
)
from .services import pay_periods, time_changes
from .services.forgotten_punch import close_forgotten_punch, parse_clock_out, stale_info
from .services.time_clock_utils import weekly_status_for_employee, week_bounds
from .services.payroll_periods import list_payroll_periods
from .services.roster import build_time_roster, shift_hours
from .shifts import active_punch_codes


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.select_related('location', 'manager').all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    pagination_class = None
    search_fields = ['name']

    def get_permissions(self):
        if self.action in ('create', 'destroy', 'reorder'):
            return [IsAuthenticated(), IsSuperAdmin()]
        if self.action in ('update', 'partial_update'):
            return [IsAuthenticated(), IsManagerOrAdmin()]
        return super().get_permissions()

    def get_queryset(self):
        qs = Department.objects.select_related('location', 'manager').annotate(
            home_count=Count('employees', distinct=True),
            shift_count=Count('shifts', distinct=True),
            section_count=Count(
                'sections',
                filter=Q(sections__is_active=True),
                distinct=True,
            ),
        )
        if self.action == 'list' and self.request.query_params.get('include_inactive') != '1':
            qs = qs.filter(is_active=True)
        return qs

    def update(self, request, *args, **kwargs):
        if not owner_or(request.user, 'hr.department:admin'):
            blocked = HARD_FIELDS.intersection(request.data.keys())
            if blocked:
                return Response(
                    {'detail': 'Only a superuser can change that field.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        old_slug = serializer.instance.slug
        serializer.save()
        if owner_or(self.request.user, 'hr.department:admin'):
            sync_program_department_slug(old_slug, serializer.instance.slug)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        deps = department_dependencies(instance)
        if any(deps.values()):
            return Response(
                {
                    'detail': 'This department still has records. Deactivate it instead.',
                    'dependencies': deps,
                },
                status=status.HTTP_409_CONFLICT,
            )
        strip_department_from_routines(instance.pk)
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'])
    def summary(self, request, pk=None):
        return Response(build_department_summary(self.get_object()))

    @action(detail=False, methods=['post'])
    def reorder(self, request):
        ids = request.data.get('ids')
        if not isinstance(ids, list):
            return Response({'detail': 'ids must be a list of department ids.'}, status=400)
        cleaned = []
        for value in ids:
            try:
                cleaned.append(int(value))
            except (TypeError, ValueError):
                return Response({'detail': 'ids must be a list of department ids.'}, status=400)
        for index, pk in enumerate(cleaned):
            Department.objects.filter(pk=pk).update(sort_order=index)
        return Response({'ok': True})


class TimeEntryViewSet(viewsets.ModelViewSet):
    serializer_class = TimeEntrySerializer
    permission_classes = [IsAuthenticated, IsEmployee]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['employee', 'date', 'status']
    ordering_fields = ['date', 'clock_in', 'created_at']
    ordering = ['-date', '-clock_in']

    def get_queryset(self):
        qs = TimeEntry.objects.select_related('employee', 'approved_by').all()
        user = self.request.user
        is_manager = manager_or(user, 'hr.time_entry:edit')
        # List/summary = "my shifts" unless a manager passes ?employee=
        if not is_manager:
            qs = qs.filter(employee=user)
        elif self.action in ('list', 'summary'):
            employee_id = self.request.query_params.get('employee')
            if employee_id and is_manager:
                qs = qs.filter(employee_id=employee_id)
            else:
                qs = qs.filter(employee=user)
        # Date range filtering
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        return qs

    def get_permissions(self):
        # Manual edit/delete of time rows is a manager/admin action; clock in/out
        # for the current user goes through create + custom actions.
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsManagerOrAdmin()]
        return super().get_permissions()

    def perform_create(self, serializer):
        """Clock-in (self) or manager-added row (any employee)."""
        user = self.request.user
        target = serializer.validated_data.get('employee') or user
        is_manager = manager_or(user, 'hr.time_entry:edit')

        # Only managers may log time for someone other than themselves.
        if target != user and not is_manager:
            raise ValidationError({'employee': 'You can only clock in for yourself.'})
        # Your own row is a punch, now: never a finished or back-dated shift (only the owner adds their own).
        if target == user and not user.is_superuser:
            for field in ('clock_in', 'clock_out', 'status', 'approved_by', 'break_minutes', 'date'):
                serializer.validated_data.pop(field, None)

        # An open shift (no clock_out) collides with an existing open shift.
        creating_open = serializer.validated_data.get('clock_out') is None
        if creating_open and TimeEntry.objects.filter(
            employee=target, clock_out__isnull=True,
        ).exists():
            raise ValidationError({'detail': 'Already clocked in.'})

        # Self clock-in needs an active Shift punch code. A manager payroll row may be blank.
        if creating_open and target == user:
            code = (serializer.validated_data.get('shift') or '').strip()
            if not code:
                raise ValidationError({'shift': 'Say which shift you are working.'})
            if code not in active_punch_codes():
                raise ValidationError({'shift': 'Pick a shift.'})

        now = timezone.now()
        defaults = {}
        if 'employee' not in serializer.validated_data:
            defaults['employee'] = user
        if 'date' not in serializer.validated_data:
            defaults['date'] = local_day(serializer.validated_data.get('clock_in') or now)
        if 'clock_in' not in serializer.validated_data:
            defaults['clock_in'] = now
        entry = serializer.save(**defaults)
        if target != user or not creating_open:
            time_changes.record(entry, TimeEntryChange.ACTION_ADDED, user)
        if creating_open:
            from apps.routines.schedule import materialize_routines
            materialize_routines()

    def perform_update(self, serializer):
        """A manager's edit, recorded. Nobody edits their own time (they ask), except the owner."""
        time_changes.refuse_own(self.request.user, [serializer.instance])
        before = time_changes.snapshot(serializer.instance)
        entry = serializer.save()
        time_changes.record(entry, TimeEntryChange.ACTION_EDITED, self.request.user, before=before)

    def perform_destroy(self, instance):
        """Soft-delete; hard purge after retention window via management command."""
        time_changes.refuse_own(self.request.user, [instance])
        before = time_changes.snapshot(instance)
        instance.deleted_at = timezone.now()
        instance.deleted_by = self.request.user
        instance.save(update_fields=['deleted_at', 'deleted_by', 'updated_at'])
        time_changes.record(instance, TimeEntryChange.ACTION_DELETED, self.request.user, before=before)

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated, IsManagerOrAdmin])
    def bulk_delete(self, request):
        """Soft-delete multiple time entries."""
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': 'No entry IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)
        entries = list(TimeEntry.objects.filter(id__in=ids))
        time_changes.refuse_own(request.user, entries)
        for entry in entries:
            pay_periods.assert_open(entry.date)
        for entry in entries:
            self.perform_destroy(entry)
        return Response({'deleted': len(entries)})

    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated, IsManagerOrAdmin])
    def history(self, request, pk=None):
        """Every change to this entry after the punch: who, when, before and after."""
        entry = TimeEntry.all_objects.filter(pk=pk).first()
        if entry is None:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(time_changes.history(entry))

    @action(detail=True, methods=['post'])
    def set_shift(self, request, pk=None):
        """Change the label on an open punch. Own row, or a manager."""
        entry = self.get_object()
        user = request.user
        is_manager = manager_or(user, 'hr.time_entry:edit')
        if entry.employee_id != user.pk and not is_manager:
            return Response({'detail': 'Not your punch.'}, status=status.HTTP_403_FORBIDDEN)
        if entry.clock_out:
            return Response({'detail': 'That punch is already closed.'}, status=status.HTTP_400_BAD_REQUEST)
        code = str(request.data.get('shift') or '').strip()
        if code not in active_punch_codes():
            return Response({'detail': 'Pick a shift.'}, status=status.HTTP_400_BAD_REQUEST)
        entry.shift = code
        entry.save(update_fields=['shift', 'updated_at'])
        from apps.routines.schedule import materialize_routines
        materialize_routines()
        return Response(TimeEntrySerializer(entry, context={'request': request}).data)

    @action(detail=True, methods=['post'])
    def clock_out(self, request, pk=None):
        """Clock out: set clock_out time and compute total_hours."""
        entry = self.get_object()
        if entry.clock_out:
            return Response(
                {'detail': 'Already clocked out.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        # A forgotten punch closed "now" becomes a 24-hour shift. The person says when they
        # left instead (fix_forgotten). A manager clocking someone else out is not stopped.
        if entry.employee_id == request.user.pk and stale_info(entry):
            return Response(
                {'detail': 'You never clocked out. Say when you left.', 'code': 'stale_punch'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if entry.on_break:
            entry.finalize_open_break()
        entry.clock_out = timezone.now()
        user = request.user
        typed_break = 'break_minutes' in request.data and entry.employee_id != user.pk and manager_or(
            user, 'hr.time_entry:edit')
        before = time_changes.snapshot(entry)
        if typed_break:  # your own breaks come from the break button, never a typed number
            entry.break_minutes = request.data.get('break_minutes', entry.break_minutes)
        entry.save()
        if typed_break:
            time_changes.record(entry, TimeEntryChange.ACTION_EDITED, user, before=before,
                                note='Break typed at clock-out')
        return Response(TimeEntrySerializer(entry).data)

    @action(detail=True, methods=['post'])
    def fix_forgotten(self, request, pk=None):
        """Close a forgotten punch at the time the person left; a manager confirms it."""
        entry = self.get_object()
        user = request.user
        is_manager = manager_or(user, 'hr.time_entry:edit')
        if entry.employee_id != user.pk and not is_manager:
            return Response({'detail': 'Not your punch.'}, status=status.HTTP_403_FORBIDDEN)
        before = time_changes.snapshot(entry)
        closed = close_forgotten_punch(entry, clock_out=parse_clock_out(request.data.get('clock_out')))
        time_changes.record(closed, TimeEntryChange.ACTION_FORGOTTEN, user, before=before)
        return Response(TimeEntrySerializer(closed).data)

    @action(detail=True, methods=['post'])
    def start_break(self, request, pk=None):
        """Start an unpaid break on the active shift."""
        entry = self.get_object()
        if entry.clock_out:
            return Response({'detail': 'Shift already ended.'}, status=status.HTTP_400_BAD_REQUEST)
        if entry.on_break:
            return Response({'detail': 'Already on break.'}, status=status.HTTP_400_BAD_REQUEST)
        entry.on_break = True
        entry.break_started_at = timezone.now()
        entry.save(update_fields=['on_break', 'break_started_at', 'updated_at'])
        return Response(TimeEntrySerializer(entry).data)

    @action(detail=True, methods=['post'])
    def end_break(self, request, pk=None):
        """End break and accumulate break minutes."""
        entry = self.get_object()
        if not entry.on_break:
            return Response({'detail': 'Not currently on break.'}, status=status.HTTP_400_BAD_REQUEST)
        entry.finalize_open_break()
        entry.save(update_fields=['break_minutes', 'on_break', 'break_started_at', 'updated_at'])
        return Response(TimeEntrySerializer(entry).data)

    @action(detail=False, methods=['get'])
    def my_pay(self, request):
        """The signed-in employee's own biweekly periods. Never takes ?employee=."""
        try:
            count = min(int(request.query_params.get('count', 6)), 26)
        except (TypeError, ValueError):
            count = 6
        periods = list_payroll_periods(count=count)
        profile = getattr(request.user, 'employee', None)
        # Off payroll (family, #121): the hours, never a pay figure.
        from .services.payroll_people import is_on_payroll
        on_payroll = is_on_payroll(request.user)
        rate = Decimal(getattr(profile, 'pay_rate', 0) or 0) if on_payroll else Decimal('0')
        first = date.fromisoformat(periods[-1]['date_from'])
        last = date.fromisoformat(periods[0]['date_to'])
        entries = list(TimeEntry.objects.filter(
            employee=request.user, date__gte=first, date__lte=last,
        ))
        rows = []
        for period in periods:
            start = date.fromisoformat(period['date_from'])
            end = date.fromisoformat(period['date_to'])
            mine = [e for e in entries if start <= e.date <= end]
            total = sum((shift_hours(e) for e in mine), Decimal('0'))
            approved = sum((shift_hours(e) for e in mine if e.status == 'approved'), Decimal('0'))
            regular, overtime = pay_periods.split_hours_by_week(mine, include_open=True)
            rows.append({
                **period,
                'shift_count': len(mine),
                'total_hours': total.quantize(Decimal('0.01')),
                'approved_hours': approved.quantize(Decimal('0.01')),
                'pending_hours': (total - approved).quantize(Decimal('0.01')),
                'overtime_hours': overtime,
                'total_pay': pay_periods.gross(regular, overtime, rate),
                'on_payroll': on_payroll,
            })
        return Response(MyPayPeriodSerializer(rows, many=True).data)

    @action(detail=False, methods=['get'])
    def my_period(self, request):
        """The Time clock tab's Mine view (#137): this pay period's days (or ``?date=``'s earlier period, #254), scheduled and worked, hours and pay so far,
        and what the scheduled shifts still ahead add. The signed-in person only; off payroll gets no pay figures."""
        from .services.my_period import my_period
        raw = request.query_params.get('date')  # any day in an earlier period (#254); never another person
        try:
            day = date.fromisoformat(raw) if raw else None
        except ValueError:
            return Response({'detail': 'Bad date.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(my_period(request.user, request=request, period_day=day))

    @action(detail=False, methods=['get'])
    def weekly_status(self, request):
        """Current user's weekly hours vs 40h limit."""
        employee_id = request.query_params.get('employee')
        user = request.user
        if employee_id and manager_or(user, 'hr.time_entry:edit'):
            from django.contrib.auth import get_user_model
            User = get_user_model()
            try:
                target = User.objects.get(pk=int(employee_id))
            except (User.DoesNotExist, ValueError, TypeError):
                return Response({'detail': 'Employee not found.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            target = user
        data = weekly_status_for_employee(target)
        return Response(WeeklyHoursStatusSerializer(data).data)

    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get the current user's active (clocked-in) entry."""
        entry = TimeEntry.objects.filter(
            employee=request.user, clock_out__isnull=True,
        ).first()
        if entry:
            data = TimeEntrySerializer(entry).data
            # Open 14 hours or more: Today asks when they left instead of showing a timer.
            data['stale'] = stale_info(entry)
            return Response(data)
        return Response(None)

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated, IsManagerOrAdmin])
    def bulk_approve(self, request):
        """Approve multiple time entries."""
        ids = request.data.get('ids', [])
        if not ids:
            return Response(
                {'detail': 'No entry IDs provided.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        entries = list(TimeEntry.objects.filter(id__in=ids, status='pending'))
        time_changes.refuse_own(request.user, entries)
        for entry in entries:
            pay_periods.assert_open(entry.date)
        for entry in entries:
            before = time_changes.snapshot(entry)
            entry.status = 'approved'
            entry.approved_by = request.user
            entry.save()
            time_changes.record(entry, TimeEntryChange.ACTION_APPROVED, request.user, before=before)
        return Response({'approved': len(entries)})

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsManagerOrAdmin])
    def approve(self, request, pk=None):
        """Approve a single time entry."""
        entry = self.get_object()
        time_changes.refuse_own(request.user, [entry])
        before = time_changes.snapshot(entry)
        entry.status = 'approved'
        entry.approved_by = request.user
        entry.save()
        time_changes.record(entry, TimeEntryChange.ACTION_APPROVED, request.user, before=before)
        return Response(TimeEntrySerializer(entry).data)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get hours summary for a period."""
        qs = self.get_queryset()
        zero = Coalesce(Sum('total_hours'), 0, output_field=DecimalField())
        data = {
            'total_hours': qs.aggregate(total=zero)['total'],
            'total_entries': qs.count(),
            'approved_hours': qs.filter(status='approved').aggregate(total=zero)['total'],
            'pending_hours': qs.filter(status='pending').aggregate(total=zero)['total'],
        }
        return Response(TimeEntrySummarySerializer(data).data)

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[IsAuthenticated, IsSuperAdmin],
    )
    def payroll(self, request):
        """Superadmin payroll rollup by employee for a date range."""
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        if not date_from or not date_to:
            return Response(
                {'detail': 'date_from and date_to are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from apps.hr.services.payroll_people import on_payroll_entries

        qs = on_payroll_entries(TimeEntry.objects.filter(
            clock_out__isnull=False,
            date__gte=date_from,
            date__lte=date_to,
        )).select_related('employee', 'employee__employee')
        rows = {}
        for entry in qs:
            key = entry.employee_id
            if key not in rows:
                profile = getattr(entry.employee, 'employee', None)
                rate = getattr(profile, 'pay_rate', None)
                rows[key] = {
                    'employee_id': key,
                    'employee_name': entry.employee.full_name,
                    'pay_rate': Decimal(rate) if rate is not None else Decimal('0'),
                    'total_hours': Decimal('0'),
                    'approved_hours': Decimal('0'),
                    'pending_hours': Decimal('0'),
                    'entry_count': 0,
                }
            hrs = shift_hours(entry)
            rows[key]['total_hours'] += hrs
            rows[key]['entry_count'] += 1
            if entry.status == 'approved':
                rows[key]['approved_hours'] += hrs
            else:
                rows[key]['pending_hours'] += hrs
        for row in rows.values():
            row['total_hours'] = row['total_hours'].quantize(Decimal('0.01'))
            row['approved_hours'] = row['approved_hours'].quantize(Decimal('0.01'))
            row['pending_hours'] = row['pending_hours'].quantize(Decimal('0.01'))
            row['total_pay'] = (row['total_hours'] * row['pay_rate']).quantize(Decimal('0.01'))
        week_start, week_end = week_bounds()
        week_hours: dict[int, Decimal] = {eid: Decimal('0') for eid in rows}
        if week_hours:
            week_entries = TimeEntry.objects.filter(
                employee_id__in=week_hours.keys(),
                date__gte=week_start,
                date__lte=week_end,
                clock_out__isnull=False,
            )
            for entry in week_entries:
                week_hours[entry.employee_id] += shift_hours(entry)
        for row in rows.values():
            row['hours_this_week'] = week_hours.get(row['employee_id'], Decimal('0')).quantize(Decimal('0.01'))
        result = sorted(rows.values(), key=lambda r: r['employee_name'].lower())
        return Response(PayrollEmployeeRowSerializer(result, many=True).data)

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[IsAuthenticated, IsSuperAdmin],
    )
    def payroll_periods(self, request):
        """Biweekly payroll periods (anchor Jun 8, 2026)."""
        count = int(request.query_params.get('count', 16))
        periods = list_payroll_periods(count=count)
        return Response(PayrollPeriodSerializer(periods, many=True).data)

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[IsAuthenticated, IsSuperAdmin],
    )
    def roster(self, request):
        """All shifts in a date range with weekly and payroll running totals."""
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        if not date_from or not date_to:
            return Response(
                {'detail': 'date_from and date_to are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        rows = build_time_roster(date_from, date_to)
        return Response(TimeEntryRosterSerializer(rows, many=True).data)


def _period_start(request):
    raw = request.data.get('date_from') if request.method == 'POST' else request.query_params.get('date_from')
    if not raw:
        return timezone.localdate()
    try:
        return date.fromisoformat(str(raw))
    except ValueError as exc:
        raise ValidationError({'date_from': 'Use YYYY-MM-DD.'}) from exc


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def pay_period_numbers_view(request):
    """The numbers to type into QuickBooks Online for one pay period: per person regular hours, overtime hours (1.5),
    rate and gross. ``?date_from=`` any day in the period (default today); ``?download=csv`` downloads them."""
    data = pay_periods.period_numbers(_period_start(request))
    if request.query_params.get('download') == 'csv':
        import csv
        import io

        from django.http import HttpResponse

        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(['Employee', 'Employee number', 'Regular hours', 'Overtime hours', 'Rate', 'Overtime rate',
                         'Regular pay', 'Overtime pay', 'Gross'])
        for row in data['rows']:
            writer.writerow([row['name'], row['employee_number'], row['regular_hours'], row['overtime_hours'],
                             row['rate'], row['overtime_rate'], row['regular_pay'], row['overtime_pay'], row['gross']])
        response = HttpResponse(out.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="pay-{data["date_from"]}-to-{data["date_to"]}.csv"'
        return response
    return Response(pay_periods.as_text(data))


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def pay_period_close_view(request):
    """Close a pay period: its time entries are locked until the owner reopens it."""
    return Response(pay_periods.close(_period_start(request), request.user))


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsSuperAdmin])
def pay_period_reopen_view(request):
    return Response(pay_periods.reopen(_period_start(request), request.user))


def _apply_request(obj, actor) -> None:
    """Apply an approved time change request to its entry, recorded in the trail."""
    entry = obj.time_entry
    before = time_changes.snapshot(entry)
    if obj.requested_clock_in is not None:
        entry.clock_in = obj.requested_clock_in
    if obj.requested_clock_out is not None:
        entry.clock_out = obj.requested_clock_out
    if obj.requested_break_minutes is not None:
        entry.break_minutes = obj.requested_break_minutes
    entry.save()
    time_changes.record(entry, TimeEntryChange.ACTION_REQUEST, actor, before=before, note=obj.reason or '')


class TimeEntryModificationRequestViewSet(viewsets.ModelViewSet):
    """
    Employees submit modification requests; Super Admin edits and approves.
    """
    serializer_class = TimeEntryModificationRequestSerializer
    permission_classes = [IsAuthenticated, IsEmployee]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['employee', 'status', 'time_entry']
    ordering = ['-created_at']
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        qs = TimeEntryModificationRequest.objects.select_related(
            'time_entry', 'employee', 'reviewed_by',
        ).all()
        if not owner_or(self.request.user, 'hr.mod_requests:triage'):
            qs = qs.filter(employee=self.request.user)
        return qs

    def get_permissions(self):
        if self.action in (
            'partial_update', 'update', 'approve', 'reject',
            'destroy', 'bulk_delete', 'bulk_approve', 'bulk_reject',
        ):
            return [IsAuthenticated(), IsSuperAdmin()]
        return super().get_permissions()

    def perform_create(self, serializer):
        user = self.request.user
        time_entry = serializer.validated_data.get('time_entry')
        if time_entry and time_entry.employee_id != user.id and not owner_or(user, 'hr.mod_requests:triage'):
            raise ValidationError({'time_entry': 'You can only request changes for your own shifts.'})
        serializer.save(employee=user)

    def perform_update(self, serializer):
        obj = self.get_object()
        if obj.status != 'pending':
            raise ValidationError({'detail': 'Only pending requests can be edited.'})
        if 'time_entry' in serializer.validated_data:
            raise ValidationError({'time_entry': 'Cannot reassign the linked shift.'})
        serializer.save()

    def perform_destroy(self, instance):
        """Soft-delete modification request."""
        instance.deleted_at = timezone.now()
        instance.deleted_by = self.request.user
        instance.save(update_fields=['deleted_at', 'deleted_by'])

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated, IsSuperAdmin])
    def bulk_delete(self, request):
        """Soft-delete multiple modification requests."""
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': 'No request IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)
        qs = TimeEntryModificationRequest.objects.filter(id__in=ids)
        count = qs.count()
        now = timezone.now()
        qs.update(deleted_at=now, deleted_by=request.user)
        return Response({'deleted': count})

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated, IsSuperAdmin])
    def bulk_approve(self, request):
        """Approve multiple pending modification requests."""
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': 'No request IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)
        approved = 0
        review_note = request.data.get('review_note', '')
        for obj in TimeEntryModificationRequest.objects.filter(id__in=ids, status='pending'):
            _apply_request(obj, request.user)
            obj.status = 'approved'
            obj.reviewed_by = request.user
            obj.review_note = review_note
            obj.reviewed_at = timezone.now()
            obj.save()
            approved += 1
        return Response({'approved': approved})

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated, IsSuperAdmin])
    def bulk_reject(self, request):
        """Reject multiple pending modification requests without changing time entries."""
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'detail': 'No request IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)
        review_note = request.data.get('review_note', '')
        now = timezone.now()
        rejected = TimeEntryModificationRequest.objects.filter(
            id__in=ids,
            status='pending',
        ).update(
            status='denied',
            reviewed_by=request.user,
            review_note=review_note,
            reviewed_at=now,
        )
        return Response({'rejected': rejected})

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsSuperAdmin])
    def approve(self, request, pk=None):
        """Approve a modification request and apply the changes to the time entry."""
        obj = self.get_object()
        if obj.status != 'pending':
            return Response(
                {'detail': 'Request is not pending.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        _apply_request(obj, request.user)

        obj.status = 'approved'
        obj.reviewed_by = request.user
        obj.review_note = request.data.get('review_note', '')
        obj.reviewed_at = timezone.now()
        obj.save()
        return Response(TimeEntryModificationRequestSerializer(obj).data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsSuperAdmin])
    def reject(self, request, pk=None):
        """Reject a modification request without applying it to the time entry."""
        obj = self.get_object()
        if obj.status != 'pending':
            return Response(
                {'detail': 'Request is not pending.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        obj.status = 'denied'
        obj.reviewed_by = request.user
        obj.review_note = request.data.get('review_note', '')
        obj.reviewed_at = timezone.now()
        obj.save()
        return Response(TimeEntryModificationRequestSerializer(obj).data)


class ShiftViewSet(viewsets.ModelViewSet):
    serializer_class = ShiftSerializer
    permission_classes = [IsAuthenticated, IsManagerOrAdmin]
    pagination_class = None
    queryset = Shift.objects.select_related('department').prefetch_related('assignments')

    def perform_create(self, serializer):
        name = serializer.validated_data.get('name') or 'shift'
        punch = serializer.validated_data.get('punch_code') or ''
        if not punch:
            import re
            punch = re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')[:20] or 'shift'
        serializer.save(punch_code=punch)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated, IsStaff])
    def clock_tiles(self, request):
        from apps.webstore.services.hours import get_hours_config

        raw = request.query_params.get('date')
        if raw:
            try:
                day = date.fromisoformat(raw)
            except ValueError as exc:
                raise ValidationError({'date': 'Use YYYY-MM-DD.'}) from exc
        else:
            cfg = get_hours_config()
            tz = ZoneInfo(cfg.get('timezone') or 'America/Chicago')
            day = timezone.now().astimezone(tz).date()
        rows = Shift.objects.filter(
            is_active=True,
            department__is_active=True,
        ).exclude(punch_code='').select_related('department').order_by(
            'department__sort_order', 'department__name', 'time_in', 'name',
        )
        return Response([
            {
                'id': row.pk,
                'name': row.name,
                'department': row.department.name,
                'department_slug': row.department.slug,
                'department_sort': row.department.sort_order,
                'punch_code': row.punch_code,
            }
            for row in rows
            if row.runs_on(day)
        ])


class ShiftAssignmentViewSet(viewsets.ModelViewSet):
    serializer_class = ShiftAssignmentSerializer
    permission_classes = [IsAuthenticated, IsManagerOrAdmin]
    pagination_class = None
    queryset = ShiftAssignment.objects.select_related(
        'employee', 'shift', 'shift__department',
    )

    def get_queryset(self):
        qs = super().get_queryset()
        shift = self.request.query_params.get('shift')
        employee = self.request.query_params.get('employee')
        if shift:
            qs = qs.filter(shift_id=shift)
        if employee:
            qs = qs.filter(employee_id=employee)
        return qs
