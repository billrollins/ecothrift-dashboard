from __future__ import annotations

import base64
import random
import re
from datetime import date, datetime, time

from django.core.files.base import ContentFile
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStaff, IsSuperAdmin
from apps.accounts.services.access import owner_or
from apps.accounts.services.staff_customer import left_q
from apps.core.files import save_upload, stream_s3
from apps.core.models import S3File
from apps.hr.models import TimeEntry
from apps.hr.shifts import shift_department, shift_label, system_key_for_punch

from .definition import merge_responses, score_responses, validate_definition
from .flags import evaluate_checker_flags
from .grading import score_spot
from .observations import record_submission
from .kinds import (
    floor_sections,
    initial_responses,
    merge_incoming,
    non_shelf_checks,
    outcome,
    owned_sections,
    submit_blockers,
    verify_context,
)
from .models import QaNudge, Routine, RoutineRun, RoutineSubmission, Section, WorkCyclePrompt
from .settings import retail_qa_settings
from .taxonomy import taxonomy
from .schedule import (
    OWN_AISLE_MESSAGE,
    RUNLESS_WALK_MESSAGE,
    SYSTEM_CROSS_CHECK,
    SYSTEM_TALLY,
    STAFF_GROUPS,
    close_if_expired,
    cover_run,
    done_this_week_queryset,
    materialize_routines,
    mine_queryset,
    overdue_queryset,
    current_shift,
    apply_spot_section,
    eligible_spot_sections,
    maybe_draw_spot,
    unseen_spot_sections,
    user_can_see_run,
    user_in_audience,
)
from .serializers import (
    RoutineRunSerializer,
    RoutineSerializer,
    RoutineSubmissionSerializer,
    SectionSerializer,
)
from .stats import routine_stats

_DATA_URL = re.compile(r'^data:(image/[\w+.-]+);base64,(.+)$', re.DOTALL)


def _sync_open_drafts(routine: Routine):
    # Only checklists rebuild from a definition. The other kinds keep their
    # runner shape; merging them against a checklist would wipe the draft.
    if routine.kind != Routine.KIND_CHECKLIST:
        return
    drafts = RoutineSubmission.objects.filter(
        routine=routine,
        status=RoutineSubmission.STATUS_DRAFT,
    )
    for draft in drafts:
        merged = merge_responses(routine.definition, draft.responses)
        if merged != draft.responses:
            draft.responses = merged
            draft.save(update_fields=['responses', 'updated_at'])


class RoutineViewSet(viewsets.ModelViewSet):
    queryset = Routine.objects.select_related('assigned_department', 'created_by').prefetch_related('assigned_users')
    serializer_class = RoutineSerializer

    # Superuser verbs that must reach a retired routine: restoring it, changing
    # it, or deleting it for good.
    ADMIN_ACTIONS = ('update', 'partial_update', 'restore', 'hard_delete', 'admin')

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'assignees'):
            return [IsAuthenticated(), IsStaff()]
        return [IsAuthenticated(), IsSuperAdmin()]

    def get_queryset(self):
        # Staff surfaces never list retired routines.
        qs = super().get_queryset()
        if self.action in self.ADMIN_ACTIONS and owner_or(self.request.user, 'routines:write'):
            return qs
        return qs.filter(is_active=True)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
        materialize_routines()

    def perform_update(self, serializer):
        routine = serializer.save()
        _sync_open_drafts(routine)
        materialize_routines()

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.system_key:
            return Response(
                {'detail': 'Program routines cannot be retired.'},
                status=400,
            )
        return super().destroy(request, *args, **kwargs)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])

    def retrieve(self, request, *args, **kwargs):
        routine = self.get_object()
        data = RoutineSerializer(routine).data
        if routine.kind != Routine.KIND_CHECKLIST:
            data['runner'] = {
                'taxonomy': taxonomy(),
                'sections': [
                    {'id': section.pk, 'name': section.name}
                    for section in floor_sections(routine)
                ],
                'non_shelf_checks': non_shelf_checks() if routine.kind == Routine.KIND_WORK_CYCLE else [],
            }
        return Response(data)

    @action(detail=False, methods=['get'], url_path='admin')
    def admin(self, request):
        """Every routine, retired ones included, with its run history. Superuser only."""
        routines = list(self.get_queryset().order_by('title'))
        stats = routine_stats(routines)
        data = RoutineSerializer(routines, many=True).data
        for routine, row in zip(routines, data):
            row['stats'] = stats[routine.pk]
            row['created_by_name'] = routine.created_by.full_name if routine.created_by_id else None
        return Response(data)

    @action(detail=True, methods=['post'])
    def restore(self, request, pk=None):
        routine = self.get_object()
        if not routine.is_active:
            routine.is_active = True
            routine.save(update_fields=['is_active', 'updated_at'])
            materialize_routines()
        return Response(RoutineSerializer(routine).data)

    @action(detail=True, methods=['delete'], url_path='hard-delete')
    def hard_delete(self, request, pk=None):
        """Gone for good, history included. Only a retired routine can go."""
        routine = self.get_object()
        if routine.is_active:
            return Response({'detail': 'Retire this routine before deleting it for good.'}, status=400)
        if routine.system_key:
            # The grade looks these up by key. Retiring one stops it; deleting
            # it would leave the scoring code reaching for something gone.
            return Response(
                {'detail': 'Program routines cannot be deleted. Retiring one is enough to stop it.'},
                status=400,
            )
        RoutineSubmission.objects.filter(run__routine=routine).delete()
        RoutineSubmission.objects.filter(routine=routine).delete()
        routine.runs.all().delete()
        routine.delete()
        return Response(status=204)

    @action(detail=False, methods=['get'])
    def assignees(self, request):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        rows = (
            User.objects.filter(is_active=True, groups__name__in=STAFF_GROUPS)
            .exclude(left_q())
            .distinct()
            .select_related('employee__department')
            .prefetch_related('groups')
            .order_by('last_name', 'first_name')
        )

        def role_of(user) -> str:
            names = {g.name for g in user.groups.all()}
            for role in ('Admin', 'Manager', 'Employee'):
                if role in names:
                    return role
            return ''

        out = []
        for u in rows:
            employee = getattr(u, 'employee', None)
            dept = employee.department if employee is not None and employee.department_id else None
            out.append({
                'id': u.pk,
                'full_name': u.full_name,
                'email': u.email,
                'role': role_of(u),
                'department_id': dept.pk if dept else None,
                'department_name': dept.name if dept else None,
            })
        return Response(out)


class SectionViewSet(viewsets.ModelViewSet):
    """Areas of the floor and who keeps them. Staff read, superusers redraw."""

    serializer_class = SectionSerializer
    pagination_class = None
    queryset = Section.objects.select_related('department', 'owner')

    # Superuser verbs that must reach a retired section: renaming it, changing
    # its keeper, restoring it, or deleting it for good.
    ADMIN_ACTIONS = ('update', 'partial_update', 'hard_delete')

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated(), IsStaff()]
        return [IsAuthenticated(), IsSuperAdmin()]

    def get_queryset(self):
        qs = super().get_queryset()
        department = self.request.query_params.get('department')
        if department:
            qs = qs.filter(department_id=department)
        if self.request.query_params.get('include_retired') == '1':
            return qs
        if self.action in self.ADMIN_ACTIONS and owner_or(self.request.user, 'routines:write'):
            return qs
        return qs.filter(is_active=True)

    def perform_create(self, serializer):
        section = serializer.save()
        materialize_routines()
        return section

    def perform_update(self, serializer):
        # An owner change redraws whose tally is whose, so today's runs follow.
        serializer.save()
        materialize_routines()

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])
        materialize_routines()

    @action(detail=True, methods=['delete'], url_path='hard-delete')
    def hard_delete(self, request, pk=None):
        """Gone for good. Only a retired section can go; past runs keep their names."""
        section = self.get_object()
        if section.is_active:
            return Response(
                {'detail': 'Retire this section before deleting it for good.'},
                status=400,
            )
        # Open tallies for this aisle have nowhere to walk. Finished ones stay
        # and drop the FK so the history is not pulled down with the aisle.
        RoutineRun.objects.filter(section=section, status=RoutineRun.STATUS_OPEN).delete()
        section.delete()
        materialize_routines()
        return Response(status=204)

    @action(detail=False, methods=['post'], url_path='reorder')
    def reorder(self, request):
        """Persist a drag: `{"ids": [...]}` in the order they should appear."""
        ids = request.data.get('ids') or []
        rows = {row.pk: row for row in Section.objects.filter(pk__in=ids)}
        changed = []
        for position, section_id in enumerate(ids):
            row = rows.get(section_id)
            if row and row.sort_order != position:
                row.sort_order = position
                changed.append(row)
        Section.objects.bulk_update(changed, ['sort_order'])
        return Response(SectionSerializer(self.get_queryset(), many=True).data)


class RoutineRunViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = RoutineRunSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    pagination_class = None

    def get_queryset(self):
        return (
            RoutineRun.objects.select_related(
                'routine', 'routine__assigned_department', 'routine__shift',
                'assigned_to', 'completed_by', 'submission', 'section', 'section__owner',
            )
            .filter(routine__is_active=True)
        )

    def retrieve(self, request, *args, **kwargs):
        run = self.get_object()
        if not owner_or(request.user, 'routines:write') and not user_can_see_run(run, request.user):
            return Response({'detail': 'Not assigned to you.'}, status=403)
        data = RoutineRunSerializer(run).data
        data['definition'] = run.routine.definition
        # Sent with the run: staff cannot read AppSetting, and the phone has to
        # enforce the same taxonomy and the same floor the server will.
        data['taxonomy'] = taxonomy() if run.routine.kind != Routine.KIND_CHECKLIST else None
        data['verify'] = verify_context(run)
        if run.routine.kind == Routine.KIND_OWNER_SPOT:
            try:
                day = datetime.fromisoformat(run.period_key).date()
            except ValueError:
                day = timezone.localdate()
            data['spot_state'] = maybe_draw_spot(run)
            run.refresh_from_db()
            leftover = eligible_spot_sections(
                run.routine, day, exclude_ids=[run.section_id] if run.section_id else [],
            )
            data['can_reroll'] = bool(leftover)
            data['generated'] = run.generated
            data['section'] = run.section_id
            data['section_name'] = run.section.name if run.section_id else ''
            data['subject'] = run.subject
        else:
            data['can_reroll'] = False
            data['spot_state'] = None
        data['sections'] = [
            {'id': section.pk, 'name': section.name}
            for section in owned_sections(run)
        ]
        draft = RoutineSubmission.objects.filter(
            run=run,
            submitted_by=request.user,
            status=RoutineSubmission.STATUS_DRAFT,
        ).first()
        if draft:
            merged = merge_incoming(run.routine, run, draft.responses)
            if merged != draft.responses:
                draft.responses = merged
                draft.save(update_fields=['responses', 'updated_at'])
        data['draft'] = RoutineSubmissionSerializer(draft).data if draft else None
        # A finished run carries what was submitted, so it can be reviewed read-only.
        data['submission'] = (
            RoutineSubmissionSerializer(run.submission).data if run.submission_id else None
        )
        return Response(data)

    @staticmethod
    def _attach_progress(rows, serialized, user):
        """How far this user's draft has got, per open run: {'answered': n, 'total': m}."""
        by_run = {
            draft.run_id: draft
            for draft in RoutineSubmission.objects.filter(
                run__in=[row.pk for row in rows],
                submitted_by=user,
                status=RoutineSubmission.STATUS_DRAFT,
            )
        }
        for row, data in zip(rows, serialized):
            draft = by_run.get(row.pk)
            if not draft or row.routine.kind != Routine.KIND_CHECKLIST:
                # Section work has no fixed number of steps, so "3 of 9" would
                # be a made-up denominator. It shows started or not.
                data['progress'] = None
                continue
            merged = merge_responses(row.routine.definition, draft.responses)
            total = sum(len(section.get('checks', [])) for section in merged.get('sections', []))
            _failed, _critical, unanswered = score_responses(merged)
            data['progress'] = {'answered': max(total - len(unanswered), 0), 'total': total}
        return serialized

    @staticmethod
    def _attach_nudges(rows, serialized, user):
        """The latest nudge on each open run (to this user, or to the whole pool), or None.

        Hearing a nudge clears the message; the note stays on the run until it is done.
        """
        latest = {}
        for nudge in (
            QaNudge.objects.filter(run__in=[row.pk for row in rows])
            .filter(Q(employee=user) | Q(employee__isnull=True))
            .exclude(ack_kind='resolved')
            .select_related('created_by')
            .order_by('created_at')
        ):
            latest[nudge.run_id] = nudge
        for row, data in zip(rows, serialized):
            nudge = latest.get(row.pk)
            data['nudge'] = {
                'id': nudge.pk,
                # Blank means the app sent it (a hard deadline passed).
                'by': (nudge.created_by.first_name or nudge.created_by.full_name) if nudge.created_by_id else '',
                'at': nudge.created_at,
                'message': nudge.message or '',
                'heard': nudge.acked_at is not None,
            } if nudge else None
        return serialized

    @action(detail=False, methods=['get'])
    def mine(self, request):
        materialize_routines()
        open_rows = list(mine_queryset(request.user))
        done_rows = list(done_this_week_queryset(request.user))
        on_demand = _on_demand_routines(request.user)
        drafts = _on_demand_drafts(request.user)
        _shift, start = start_with_run(request.user, open_rows)
        open_data = self._attach_progress(
            open_rows, RoutineRunSerializer(open_rows, many=True).data, request.user,
        )
        return Response({
            'open': self._attach_nudges(open_rows, open_data, request.user),
            # The run Today leads with; every routine surface reads this same list.
            'start_with_id': start.pk if start else None,
            'done': RoutineRunSerializer(done_rows, many=True).data,
            'on_demand': RoutineSerializer(on_demand, many=True).data,
            'drafts': [_draft_row(row) for row in drafts],
            'idle_prompt_minutes': int(retail_qa_settings()['idle_prompt_minutes']),
        })

    @action(detail=True, methods=['post'])
    def cover(self, request, pk=None):
        """Take an absent person's run. The aisle still needs walking."""
        run = get_object_or_404(RoutineRun, pk=pk, routine__is_active=True)
        if run.status != RoutineRun.STATUS_OPEN:
            return Response({'detail': 'That run is already closed.'}, status=400)
        if close_if_expired(run):
            return Response({'detail': 'This run is missed.'}, status=400)
        if run.assigned_to_id is None:
            return Response({'detail': 'A pooled run is already open to anyone.'}, status=400)
        if run.assigned_to_id == request.user.pk:
            return Response({'detail': 'That one is already yours.'}, status=400)
        if not owner_or(request.user, 'routines:write') and not user_in_audience(run.routine, request.user):
            return Response({'detail': 'This one is not yours to cover.'}, status=403)
        if run.routine.system_key == SYSTEM_TALLY:
            # A section check moves for today only, aisle by aisle; the owner stays the owner.
            from .command_center import cover_owner_tally_today, cover_section_today

            try:
                if run.section_scoped and run.section_id:
                    run = cover_section_today(
                        section=run.section, helper=request.user,
                        day=date.fromisoformat(run.period_key), marked_by=request.user,
                    )
                else:
                    run = cover_owner_tally_today(run=run, helper=request.user, marked_by=request.user)
            except ValueError as exc:
                return Response({'detail': str(exc)}, status=400)
            return Response(RoutineRunSerializer(run).data)
        if RoutineRun.objects.filter(
            routine=run.routine,
            period_key=run.period_key,
            assigned_to=request.user,
        ).exclude(pk=run.pk).exists():
            return Response({'detail': 'You already have a run for this period.'}, status=400)
        cover_run(run, request.user)
        return Response(RoutineRunSerializer(run).data)

    @action(detail=True, methods=['post'], url_path='early-check')
    def early_check(self, request, pk=None):
        """The assignee asks to walk this cross-check before the section check."""
        run = get_object_or_404(RoutineRun, pk=pk, routine__is_active=True)
        if run.routine.system_key != SYSTEM_CROSS_CHECK:
            return Response({'detail': 'Only a cross-check can be requested early.'}, status=400)
        if run.status != RoutineRun.STATUS_OPEN:
            return Response({'detail': 'That run is already closed.'}, status=400)
        if not owner_or(request.user, 'routines:write') and run.assigned_to_id != request.user.pk:
            return Response({'detail': 'That cross-check is not yours.'}, status=403)
        existing = QaNudge.objects.filter(
            run=run, source='early_check', acked_at__isnull=True,
        ).first()
        if existing:
            return Response({'ok': True, 'nudge_id': existing.pk})
        section_name = run.section.name if run.section_id else (run.subject or 'this section')
        who = request.user.full_name or 'A checker'
        nudge = QaNudge.objects.create(
            run=run,
            created_by=request.user,
            source='early_check',
            employee=None,
            message=f'{who} asked to cross-check {section_name} before the section check.',
        )
        return Response({'ok': True, 'nudge_id': nudge.pk})

    @action(detail=True, methods=['post'], url_path='reroll-section')
    def reroll_section(self, request, pk=None):
        """Pick a different unseen aisle for today's owner spot check."""
        run = get_object_or_404(RoutineRun, pk=pk, routine__is_active=True)
        if not owner_or(request.user, 'routines:write') and not user_can_see_run(run, request.user):
            return Response({'detail': 'Not assigned to you.'}, status=403)
        if run.status != RoutineRun.STATUS_OPEN:
            return Response({'detail': 'That run is already closed.'}, status=400)
        if close_if_expired(run):
            return Response({'detail': 'This run is missed.'}, status=400)
        if run.routine.kind != Routine.KIND_OWNER_SPOT:
            return Response({'detail': 'Only an owner spot check can change section.'}, status=400)
        try:
            day = datetime.fromisoformat(run.period_key).date()
        except ValueError:
            day = timezone.localdate()
        leftover = eligible_spot_sections(
            run.routine, day, exclude_ids=[run.section_id] if run.section_id else [],
        )
        if not leftover:
            return Response({'detail': 'Nothing else has been tallied yet.'}, status=400)
        previous = run.section
        section = random.choice(leftover)
        apply_spot_section(run, section, day, from_section=previous)
        for draft in RoutineSubmission.objects.filter(
            run=run, status=RoutineSubmission.STATUS_DRAFT,
        ):
            responses = dict(draft.responses or {})
            responses['audit'] = {
                'section_id': section.pk,
                'section_name': section.name,
                'photo': None,
                'photo_file_id': None,
                'items_inspected': 0,
                'counts': {},
                'flags': [],
                'notes': '',
            }
            draft.responses = responses
            draft.save(update_fields=['responses', 'updated_at'])
        data = RoutineRunSerializer(run).data
        leftover = eligible_spot_sections(run.routine, day, exclude_ids=[section.pk])
        data['can_reroll'] = bool(leftover)
        data['spot_state'] = 'ready'
        data['generated'] = run.generated
        return Response(data)

    @action(detail=False, methods=['get'], url_path='overdue-report')
    def overdue_report(self, request):
        rows = list(overdue_queryset())
        by_person: dict[int | str, dict] = {}
        by_dept: dict[str, dict] = {}
        for row in rows:
            data = RoutineRunSerializer(row).data
            if row.assigned_to_id:
                person = by_person.setdefault(row.assigned_to_id, {
                    'user_id': row.assigned_to_id,
                    'name': data['assigned_to_name'],
                    'department_name': data['department_name'],
                    'count': 0,
                    'items': [],
                })
                person['count'] += 1
                person['items'].append(data)
            else:
                person = by_person.setdefault('team', {
                    'user_id': None,
                    'name': 'Team (pooled)',
                    'department_name': data['department_name'],
                    'count': 0,
                    'items': [],
                })
                person['count'] += 1
                person['items'].append(data)
            dept_name = data['department_name'] or 'Unassigned'
            dept = by_dept.setdefault(dept_name, {
                'department_name': dept_name,
                'count': 0,
                'people': set(),
            })
            dept['count'] += 1
            if row.assigned_to_id:
                dept['people'].add(row.assigned_to_id)
        people = []
        for row in by_person.values():
            people.append(row)
        departments = [
            {
                'department_name': d['department_name'],
                'count': d['count'],
                'people': len(d['people']),
            }
            for d in by_dept.values()
        ]
        return Response({
            'count': len(rows),
            'by_person': people,
            'by_department': departments,
        })


class RoutineSubmissionViewSet(viewsets.ModelViewSet):
    serializer_class = RoutineSubmissionSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        qs = RoutineSubmission.objects.select_related('routine', 'run', 'submitted_by')
        if not owner_or(self.request.user, 'routines:write'):
            qs = qs.filter(submitted_by=self.request.user)
        return qs

    def create(self, request, *args, **kwargs):
        routine_id = request.data.get('routine')
        run_id = request.data.get('run')
        routine = get_object_or_404(Routine, pk=routine_id, is_active=True)
        run = None
        if run_id:
            run = get_object_or_404(RoutineRun, pk=run_id, routine=routine)
            if not user_can_see_run(run, request.user):
                return Response({'detail': 'Not assigned to you.'}, status=403)
            if run.status != RoutineRun.STATUS_OPEN:
                return Response({'detail': 'This run is already closed.'}, status=400)
            if close_if_expired(run):
                return Response({'detail': 'This run is missed.'}, status=400)
            if (
                routine.kind == Routine.KIND_SECTION_AUDIT
                and run.section_id
                and run.section.owner_id == request.user.pk
            ):
                return Response({'detail': OWN_AISLE_MESSAGE}, status=400)
            existing = RoutineSubmission.objects.filter(
                run=run, submitted_by=request.user, status=RoutineSubmission.STATUS_DRAFT,
            ).first()
            if existing:
                merged = merge_incoming(routine, run, existing.responses)
                if merged != existing.responses:
                    existing.responses = merged
                    existing.save(update_fields=['responses', 'updated_at'])
                return Response(RoutineSubmissionSerializer(existing).data)
        if not run_id:
            if routine.kind in (Routine.KIND_SECTION_TALLY, Routine.KIND_SECTION_AUDIT):
                return Response({'detail': RUNLESS_WALK_MESSAGE}, status=400)
            existing = RoutineSubmission.objects.filter(
                routine=routine,
                run__isnull=True,
                submitted_by=request.user,
                status=RoutineSubmission.STATUS_DRAFT,
            ).first()
            if existing:
                incoming_mode = request.data.get('mode')
                if incoming_mode and existing.routine.kind == Routine.KIND_WORK_CYCLE:
                    merged = merge_incoming(routine, None, {
                        **(existing.responses or {}),
                        'mode': incoming_mode,
                    })
                    if merged != existing.responses:
                        existing.responses = merged
                        existing.save(update_fields=['responses', 'updated_at'])
                return Response(RoutineSubmissionSerializer(existing).data)
        if routine.kind == Routine.KIND_CHECKLIST:
            errors = validate_definition(routine.definition or {})
            if errors:
                return Response({'detail': errors}, status=400)
        submission = RoutineSubmission.objects.create(
            routine=routine,
            run=run,
            submitted_by=request.user,
            responses=initial_responses(
                routine, run, mode=str(request.data.get('mode') or ''),
            ),
        )
        return Response(RoutineSubmissionSerializer(submission).data, status=201)

    def partial_update(self, request, *args, **kwargs):
        submission = self.get_object()
        if submission.status != RoutineSubmission.STATUS_DRAFT:
            return Response({'detail': 'Submitted checklists cannot be edited.'}, status=400)
        if submission.submitted_by_id != request.user.pk:
            return Response({'detail': 'Not your draft.'}, status=403)
        incoming = request.data.get('responses', submission.responses)
        submission.responses = merge_incoming(
            submission.routine, submission.run, incoming,
        )
        submission.save(update_fields=['responses', 'updated_at'])
        return Response(RoutineSubmissionSerializer(submission).data)

    def destroy(self, request, *args, **kwargs):
        """Cancel: throw the draft away. A submitted row stays."""
        submission = self.get_object()
        if submission.status != RoutineSubmission.STATUS_DRAFT:
            return Response({'detail': 'Submitted checklists cannot be discarded.'}, status=400)
        if submission.submitted_by_id != request.user.pk:
            return Response({'detail': 'Not your draft.'}, status=403)
        submission.delete()
        return Response(status=204)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        submission = self.get_object()
        if submission.status != RoutineSubmission.STATUS_DRAFT:
            return Response({'detail': 'Already submitted.'}, status=400)
        if submission.submitted_by_id != request.user.pk:
            return Response({'detail': 'Not your draft.'}, status=403)
        if submission.run_id and close_if_expired(submission.run):
            return Response({'detail': 'This run is missed.'}, status=400)
        routine = submission.routine
        incoming = request.data.get('responses', submission.responses)
        responses = merge_incoming(routine, submission.run, incoming)
        responses = _extract_photos(responses, user=request.user, submission_id=submission.pk)
        blockers = submit_blockers(
            routine, responses, run=submission.run, submitter_id=submission.submitted_by_id,
        )
        if blockers:
            return Response({'detail': blockers}, status=400)
        failed, critical = outcome(routine, responses)
        now = timezone.now()
        submission.responses = responses
        submission.failed_count = failed
        submission.has_critical_fail = critical
        submission.status = RoutineSubmission.STATUS_SUBMITTED
        submission.submitted_at = now
        submission.save()
        if submission.run_id:
            run = submission.run
            if run.status == RoutineRun.STATUS_OPEN:
                run.status = RoutineRun.STATUS_DONE
                run.submission = submission
                run.completed_at = now
                run.completed_by = request.user
                run.save(update_fields=[
                    'status', 'submission', 'completed_at', 'completed_by',
                ])
                from .command_center import resolve_nudges_for_run
                resolve_nudges_for_run(run)
        record_submission(submission)
        evaluate_checker_flags(request.user, as_of=now)
        if routine.kind == Routine.KIND_FRESH_TAGS:
            from .kinds import record_fresh_tag_misses

            record_fresh_tag_misses(submission.run, responses, request.user)
        payload = RoutineSubmissionSerializer(submission).data
        if submission.routine.kind == submission.routine.KIND_OWNER_SPOT and submission.run_id:
            from .settings import retail_qa_settings
            scored = score_spot(submission.run, retail_qa_settings())
            if scored:
                payload['spot_score'] = scored
                run = submission.run
                generated = dict(run.generated or {})
                generated['spot_score'] = scored
                run.generated = generated
                run.save(update_fields=['generated'])
        return Response(payload)

    @action(detail=True, methods=['get'], url_path='photos/(?P<file_id>[0-9]+)')
    def photo(self, request, pk=None, file_id=None):
        submission = self.get_object()
        s3 = get_object_or_404(S3File, pk=file_id)
        prefix = f'routines/submissions/{submission.pk}/'
        if not s3.key.startswith(prefix):
            return Response({'detail': 'Not found.'}, status=404)
        return stream_s3(s3)


def _store_photo(holder: dict, *, user, submission_id: int) -> None:
    """Swap an inline data URL on `holder` for a stored file and its stream URL."""
    photo = holder.get('photo')
    if not isinstance(photo, str) or not photo.startswith('data:'):
        return
    match = _DATA_URL.match(photo)
    if not match:
        return
    content_type, raw_b64 = match.group(1), match.group(2)
    try:
        raw = base64.b64decode(raw_b64)
    except (ValueError, TypeError):
        return
    ext = '.jpg' if 'jpeg' in content_type or 'jpg' in content_type else '.png'
    uploaded = ContentFile(raw, name=f'check{ext}')
    uploaded.content_type = content_type
    s3 = save_upload(uploaded, user=user, key_prefix=f'routines/submissions/{submission_id}')
    holder['photo'] = f'/api/routines/submissions/{submission_id}/photos/{s3.pk}/'
    holder['photo_file_id'] = s3.pk


def _extract_photos(responses, *, user, submission_id: int) -> dict:
    """Every photo in any response shape, stored and replaced by its URL."""
    if not isinstance(responses, dict):
        return responses
    holders: list[dict] = []
    for section in responses.get('sections') or []:
        if not isinstance(section, dict):
            continue
        holders.extend(check for check in section.get('checks') or [] if isinstance(check, dict))
        if 'counts' in section:
            holders.append(section)
    if isinstance(responses.get('audit'), dict):
        holders.append(responses['audit'])
    if isinstance(responses.get('shelf'), dict):
        holders.append(responses['shelf'])
    if 'items_inspected' in responses:
        holders.append(responses)
    verify = responses.get('verify')
    if isinstance(verify, dict):
        holders.extend(
            row for row in (verify.get('checks') or []) if isinstance(row, dict)
        )
    for holder in holders:
        _store_photo(holder, user=user, submission_id=submission_id)
    return responses


def _on_demand_drafts(user):
    """Drafts with no scheduled run. A due run already carries its own Continue."""
    return list(
        RoutineSubmission.objects.filter(
            submitted_by=user,
            status=RoutineSubmission.STATUS_DRAFT,
            routine__is_active=True,
            routine__trigger=Routine.TRIGGER_ON_DEMAND,
            run__isnull=True,
        )
        .select_related('routine')
        .order_by('-started_at')
    )


def _on_demand_routines(user):
    punch = current_shift(user)
    rows = []
    for routine in Routine.objects.filter(
        is_active=True, trigger=Routine.TRIGGER_ON_DEMAND,
    ).order_by('title'):
        if user_in_audience(routine, user, shift=punch):
            rows.append(routine)
    return rows


def _draft_row(submission: RoutineSubmission) -> dict:
    responses = submission.responses if isinstance(submission.responses, dict) else {}
    shelf = responses.get('shelf') if isinstance(responses.get('shelf'), dict) else {}
    return {
        'id': submission.pk,
        'routine': submission.routine_id,
        'routine_title': submission.routine.title,
        'kind': submission.routine.kind,
        'mode': responses.get('mode') or '',
        'section_name': shelf.get('section_name') or '',
        'started_at': submission.started_at,
        'href': (
            f'/routines/run/{submission.run_id}'
            if submission.run_id
            else f'/routines/run/new?routine={submission.routine_id}&draft={submission.pk}'
        ),
        'run': submission.run_id,
    }


class WorkCyclePromptView(APIView):
    """`POST /api/routines/work-cycle/prompt/` - the register was idle; they answered."""

    permission_classes = [IsAuthenticated, IsStaff]

    def post(self, request):
        outcome = str(request.data.get('outcome') or '')
        allowed = {choice for choice, _label in WorkCyclePrompt.OUTCOME_CHOICES}
        if outcome not in allowed:
            return Response({'detail': 'Say whether they started a walk or dismissed.'}, status=400)
        try:
            idle_seconds = max(int(request.data.get('idle_seconds') or 0), 0)
        except (TypeError, ValueError):
            idle_seconds = 0
        shown_at = request.data.get('shown_at')
        try:
            shown = datetime.fromisoformat(str(shown_at).replace('Z', '+00:00')) if shown_at else timezone.now()
        except (TypeError, ValueError):
            shown = timezone.now()
        if timezone.is_naive(shown):
            shown = timezone.make_aware(shown)
        submission_id = request.data.get('submission')
        submission = None
        if submission_id:
            submission = RoutineSubmission.objects.filter(
                pk=submission_id, submitted_by=request.user,
            ).first()
        register_id = request.data.get('register')
        from apps.pos.models import Register
        register = Register.objects.filter(pk=register_id).first() if register_id else None
        row = WorkCyclePrompt.objects.create(
            user=request.user,
            register=register,
            shown_at=shown,
            answered_at=timezone.now(),
            idle_seconds=idle_seconds,
            outcome=outcome,
            submission=submission,
        )
        return Response({
            'id': row.pk,
            'outcome': row.outcome,
            'idle_seconds': row.idle_seconds,
            'shown_at': row.shown_at,
            'answered_at': row.answered_at,
        }, status=201)


def start_with_run(user, open_rows):
    """``(shift code, run)``: the one run to start with for this punch, or None.

    Shared by Today and ``runs/mine/`` so every routine surface points at the same first job:
    a shift-locked run (earliest due), else the checklist for the shift punched into.
    """
    entry = TimeEntry.objects.filter(employee=user, clock_out__isnull=True).first()
    shift = (entry.shift if entry else '') or ''
    system_key = system_key_for_punch(shift)
    locked = [
        row for row in open_rows
        if row.status == RoutineRun.STATUS_OPEN and getattr(row.routine, 'shift_locked', False)
    ]
    if locked:
        return shift, min(locked, key=lambda row: row.routine.due_time or time.max)
    if system_key:
        return shift, next(
            (
                row for row in open_rows
                if row.routine.system_key == system_key and row.status == RoutineRun.STATUS_OPEN
            ),
            None,
        )
    return shift, None


class TodayView(APIView):
    """`GET /api/routines/today/` - Day at a glance for the current punch."""

    permission_classes = [IsAuthenticated, IsStaff]

    def get(self, request):
        materialize_routines()
        language = getattr(request.user, 'language', 'en') or 'en'
        open_rows = list(mine_queryset(request.user))
        shift, start = start_with_run(request.user, open_rows)
        start_payload = None
        verify_of = None
        if start is not None:
            start_payload = RoutineRunViewSet._attach_progress(
                [start], RoutineRunSerializer([start], many=True).data, request.user,
            )[0]
            if start.routine.verifies_id:
                verify_of = start.routine.verifies.title
        rest = [
            row for row in open_rows
            if start is None or row.pk != start.pk
        ]
        return Response({
            'shift': shift,
            'shift_label': shift_label(shift, language) if shift else '',
            'shift_department': shift_department(shift, language) if shift else '',
            'start_with': start_payload,
            'verify_of': verify_of,
            'open': RoutineRunViewSet._attach_progress(
                rest, RoutineRunSerializer(rest, many=True).data, request.user,
            ),
            'drafts': [_draft_row(row) for row in _on_demand_drafts(request.user)],
            'on_demand': RoutineSerializer(_on_demand_routines(request.user), many=True).data,
            'language': language,
        })
