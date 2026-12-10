"""#256: one person owns the restrooms a week at a time; Mon/Thu pop-up at clock-in; managers' card."""
from datetime import date, datetime, timedelta
from unittest.mock import patch

from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import EmployeeProfile, User
from apps.hr.models import TimeEntry
from apps.webstore.services.hours import _local_now

from .models import RoutineRotation, RoutineRun
from .rotation import board, monday_of, owner_id_for_week
from .schedule import materialize_routines

MON = date(2026, 12, 7)


def _staff(email, first, role='Employee'):
    group, _ = Group.objects.get_or_create(name=role)
    user = User.objects.create_user(email=email, password='x', first_name=first, last_name='X', is_staff=True)
    user.groups.add(group)
    EmployeeProfile.objects.create(user=user, employee_number=email[:10], hire_date=date(2026, 1, 1))
    return user


class RotationTests(APITestCase):
    def setUp(self):
        # The migration seeds Clean Restrooms (Mon + Thu) with its rotation; the test DB has no staff, so set the order.
        self.rotation = RoutineRotation.objects.select_related('routine').get()
        self.routine = self.rotation.routine
        self.carrie = _staff('carrie@example.com', 'Carrie')
        self.jess = _staff('jess@example.com', 'Jess')
        self.sam = _staff('sam@example.com', 'Sam')
        self.manager = _staff('boss@example.com', 'Boss', role='Manager')
        self.rotation.order = [self.carrie.pk, self.jess.pk, self.sam.pk]
        self.rotation.start_week = MON
        self.rotation.save()
        type(self.routine).objects.filter(pk=self.routine.pk).update(
            created_at=timezone.make_aware(datetime(2026, 12, 7, 8)))
        self.routine.refresh_from_db()
        self.rotation.routine = self.routine

    def test_no_owner_before_the_rotation_began(self):
        self.assertIsNone(owner_id_for_week(self.rotation, date(2026, 11, 30)))

    def test_seeded_routine_is_mon_and_thu(self):
        self.assertEqual(self.routine.title, 'Clean Restrooms')
        self.assertEqual(self.routine.weekdays, [0, 3])

    def test_owner_turns_weekly_and_a_swap_wins(self):
        self.assertEqual(owner_id_for_week(self.rotation, date(2026, 12, 10)), self.carrie.pk)
        self.assertEqual(owner_id_for_week(self.rotation, date(2026, 12, 14)), self.jess.pk)
        self.assertEqual(owner_id_for_week(self.rotation, date(2026, 12, 21)), self.sam.pk)
        self.assertEqual(owner_id_for_week(self.rotation, date(2026, 12, 28)), self.carrie.pk)
        self.rotation.swaps = {'2026-12-14': self.sam.pk}
        self.assertEqual(owner_id_for_week(self.rotation, date(2026, 12, 17)), self.sam.pk)
        self.assertEqual(owner_id_for_week(self.rotation, date(2026, 12, 21)), self.sam.pk)

    def test_runs_go_to_the_week_owner_on_mon_and_thu_only(self):
        materialize_routines(MON)
        materialize_routines(MON + timedelta(days=1))
        materialize_routines(MON + timedelta(days=3))
        runs = RoutineRun.objects.filter(routine=self.routine)
        self.assertEqual(sorted(runs.values_list('period_key', flat=True)), ['2026-12-07', '2026-12-10'])
        self.assertEqual(set(runs.values_list('assigned_to_id', flat=True)), {self.carrie.pk})

    def test_a_swap_moves_the_open_run(self):
        # The clock is held at that Monday noon. On the real clock the run is "missed" once Monday ends,
        # a missed run stays with its owner, and this test failed from 2026-12-08 on.
        with patch('apps.routines.schedule._local_now', return_value=_local_now(datetime(2026, 12, 7, 12))):
            materialize_routines(MON)
            self.rotation.swaps = {MON.isoformat(): self.jess.pk}
            self.rotation.save()
            materialize_routines(MON)
        runs = RoutineRun.objects.filter(routine=self.routine, period_key=MON.isoformat())
        self.assertEqual(list(runs.values_list('assigned_to_id', flat=True)), [self.jess.pk])
        self.assertEqual(runs.get().status, RoutineRun.STATUS_OPEN)

    def test_a_swap_after_the_day_ended_leaves_the_missed_run(self):
        monday_noon = _local_now(datetime(2026, 12, 7, 12))
        tuesday_noon = _local_now(datetime(2026, 12, 8, 12))
        with patch('apps.routines.schedule._local_now', return_value=monday_noon):
            materialize_routines(MON)
        self.rotation.swaps = {MON.isoformat(): self.jess.pk}
        self.rotation.save()
        with patch('apps.routines.schedule._local_now', return_value=tuesday_noon):
            materialize_routines(MON + timedelta(days=1))
        runs = RoutineRun.objects.filter(routine=self.routine, period_key=MON.isoformat())
        self.assertEqual(
            list(runs.values_list('assigned_to_id', 'status')), [(self.carrie.pk, RoutineRun.STATUS_MISSED)])

    def _today_run(self, user):
        self.rotation.order = [user.pk]
        self.rotation.save()
        today = timezone.localdate()
        return RoutineRun.objects.create(
            routine=self.routine, period_key=today.isoformat(), assigned_to=user,
            due_at=timezone.make_aware(datetime.combine(today, datetime.min.time())) + timedelta(hours=17),
        )

    def test_prompt_only_while_clocked_in_then_done(self):
        run = self._today_run(self.carrie)
        self.client.force_authenticate(self.carrie)
        res = self.client.get('/api/routines/rotation/prompt/')
        self.assertEqual(res.data['runs'], [])
        forgotten = TimeEntry.objects.create(
            employee=self.carrie, date=timezone.localdate() - timedelta(days=3),
            clock_in=timezone.now() - timedelta(days=3))
        self.assertEqual(self.client.get('/api/routines/rotation/prompt/').data['runs'], [])
        forgotten.delete()
        TimeEntry.objects.create(employee=self.carrie, date=timezone.localdate(), clock_in=timezone.now())
        res = self.client.get('/api/routines/rotation/prompt/')
        self.assertEqual([row['id'] for row in res.data['runs']], [run.pk])
        self.client.force_authenticate(self.jess)
        self.assertEqual(self.client.post(f'/api/routines/rotation/runs/{run.pk}/done/').status_code, 403)
        self.client.force_authenticate(self.carrie)
        self.assertEqual(self.client.post(f'/api/routines/rotation/runs/{run.pk}/done/').status_code, 200)
        run.refresh_from_db()
        self.assertEqual(run.status, RoutineRun.STATUS_DONE)
        self.assertEqual(run.completed_by, self.carrie)
        self.assertEqual(self.client.get('/api/routines/rotation/prompt/').data['runs'], [])
        self.assertEqual(self.client.post(f'/api/routines/rotation/runs/{run.pk}/done/').status_code, 400)

    def test_board_is_for_managers_and_shows_done_days(self):
        RoutineRun.objects.create(
            routine=self.routine, period_key=MON.isoformat(), assigned_to=self.carrie,
            due_at=timezone.now(), status=RoutineRun.STATUS_DONE, completed_at=timezone.now(), completed_by=self.carrie,
        )
        data = board(self.rotation, today=MON + timedelta(days=2))
        current = next(row for row in data['weeks'] if row['is_current'])
        self.assertEqual(current['owner_id'], self.carrie.pk)
        self.assertEqual([day['status'] for day in current['days']], ['done', 'upcoming'])
        self.client.force_authenticate(self.carrie)
        self.assertEqual(self.client.get('/api/routines/rotation/').status_code, 403)
        self.client.force_authenticate(self.manager)
        res = self.client.get('/api/routines/rotation/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['rotations'][0]['routine_id'], self.routine.pk)

    def test_new_order_keeps_this_weeks_owner(self):
        self.client.force_authenticate(self.manager)
        this_week = owner_id_for_week(self.rotation, timezone.localdate())
        new_order = [self.sam.pk, self.jess.pk, self.carrie.pk]
        res = self.client.patch(f'/api/routines/rotation/{self.routine.pk}/', {'order': new_order}, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        self.rotation.refresh_from_db()
        self.assertEqual(owner_id_for_week(self.rotation, timezone.localdate()), this_week)
        bad = self.client.patch(f'/api/routines/rotation/{self.routine.pk}/', {'order': [self.sam.pk, self.sam.pk]},
                                format='json')
        self.assertEqual(bad.status_code, 400)

    def test_swap_a_week_and_clear_it(self):
        self.client.force_authenticate(self.manager)
        week = (monday_of(timezone.localdate()) + timedelta(weeks=1)).isoformat()
        url = f'/api/routines/rotation/{self.routine.pk}/'
        self.assertEqual(self.client.patch(url, {'week': week, 'user_id': self.sam.pk}, format='json').status_code, 200)
        self.rotation.refresh_from_db()
        self.assertEqual(self.rotation.swaps, {week: self.sam.pk})
        self.assertEqual(self.client.patch(url, {'week': week, 'user_id': None}, format='json').status_code, 200)
        self.rotation.refresh_from_db()
        self.assertEqual(self.rotation.swaps, {})
        past = (monday_of(timezone.localdate()) - timedelta(weeks=1)).isoformat()
        self.assertEqual(self.client.patch(url, {'week': past, 'user_id': self.sam.pk}, format='json').status_code, 400)
