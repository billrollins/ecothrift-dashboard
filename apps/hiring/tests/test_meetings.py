"""#243: check-ins are private meetings (and 1:1s, PIPs); people who left drop off every staff list."""
from datetime import date, timedelta

from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import EmployeeProfile, User
from apps.hiring import checkins
from apps.hiring.models import CheckIn


def _user(email, role, *, superuser=False):
    user = User.objects.create_user(email=email, first_name=email.split('@')[0].title(), last_name='Test',
                                    password='test-pass-123', is_superuser=superuser)
    user.groups.add(Group.objects.get_or_create(name=role)[0])
    return user


def _client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


class MeetingPrivacyTests(TestCase):
    def setUp(self):
        self.owner = _user('owner@example.com', 'Admin', superuser=True)
        self.boss = _user('boss@example.com', 'Manager')
        self.carrie = _user('carrie@example.com', 'Manager')
        self.other_manager = _user('other@example.com', 'Manager')
        self.worker = _user('worker@example.com', 'Employee')
        self.bystander = _user('bystander@example.com', 'Employee')
        today = timezone.localdate()
        made = _client(self.boss).post('/api/hiring/checkins/meetings/', {
            'user': self.worker.pk, 'kind': 'pip', 'due_date': str(today + timedelta(days=2)), 'meet_time': '14:30',
            'minutes': 45, 'location': 'Office', 'topic': 'Attendance', 'invitees': [self.carrie.pk]}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        self.meeting = CheckIn.objects.get(pk=made.data['id'])

    def test_made_with_its_manager_invitees_time_and_label(self):
        m = self.meeting
        self.assertEqual((m.kind, m.day, m.manager_id, str(m.meet_time)), ('pip', 0, self.boss.pk, '14:30:00'))
        self.assertEqual(list(m.invitees.values_list('pk', flat=True)), [self.carrie.pk])
        self.assertEqual((m.label, m.minutes, m.location), ('Attendance', 45, 'Office'))
        self.assertEqual([q['key'] for q in checkins.full_form(m)['questions']], ['issue', 'happening', 'expectations'])

    def test_only_invited_and_owner_see_it(self):
        url = f'/api/hiring/checkins/{self.meeting.pk}/'
        for user in (self.owner, self.boss, self.carrie):
            self.assertEqual(_client(user).get(url).status_code, 200, user.email)
            ids = [r['id'] for r in _client(user).get('/api/hiring/checkins/?when=all').data]
            self.assertIn(self.meeting.pk, ids, user.email)
        # A manager not invited: not in the list, and every endpoint answers 404 (it does not exist for them).
        other = _client(self.other_manager)
        self.assertNotIn(self.meeting.pk, [r['id'] for r in other.get('/api/hiring/checkins/?when=all').data])
        self.assertEqual(other.get(url).status_code, 404)
        self.assertEqual(other.patch(url, {'topic': 'x'}, format='json').status_code, 404)
        self.assertEqual(other.post(f'{url}skip/', {'reason': 'x'}, format='json').status_code, 404)
        self.assertEqual(other.post(f'{url}sign/', {}, format='json').status_code, 404)
        self.assertEqual(other.get(f'{url}pdf/').status_code, 404)
        # Plain staff never reach the manager endpoints, and see no one else's meetings.
        bystander = _client(self.bystander)
        self.assertIn(bystander.get(url).status_code, (403, 404))
        self.assertIn(bystander.get('/api/hiring/checkins/?when=all').status_code, (403, 404))
        self.assertEqual(bystander.get('/api/hiring/me/checkins/').data, [])

    def test_the_employee_sees_their_own_meeting(self):
        mine = _client(self.worker).get('/api/hiring/me/checkins/').data
        self.assertEqual([(r['id'], r['label']) for r in mine], [(self.meeting.pk, 'Attendance')])
        self.assertNotIn('answers', mine[0])

    def test_invite_and_uninvite(self):
        url = f'/api/hiring/checkins/{self.meeting.pk}/'
        boss = _client(self.boss)
        self.assertEqual(boss.patch(url, {'invitees': [self.other_manager.pk]}, format='json').status_code, 200)
        self.assertEqual(_client(self.other_manager).get(url).status_code, 200)
        self.assertEqual(_client(self.carrie).get(url).status_code, 404)  # no longer invited
        left = _user('gone@example.com', 'Manager')
        left.is_active = False
        left.save()
        bad = boss.patch(url, {'invitees': [left.pk]}, format='json')
        self.assertEqual(bad.status_code, 400)

    def test_bad_kind_refused(self):
        bad = _client(self.boss).post('/api/hiring/checkins/meetings/', {
            'user': self.worker.pk, 'kind': 'checkin', 'due_date': str(timezone.localdate() + timedelta(days=7))}, format='json')
        self.assertEqual(bad.status_code, 400)


class LeftStaffDropOffTests(TestCase):
    """Bill 2026-12-02: someone marked inactive (or whose job ended) is gone from onboarding, check-ins and reminders."""

    def setUp(self):
        self.owner = _user('owner@example.com', 'Admin', superuser=True)
        self.worker = _user('worker@example.com', 'Employee')
        self.gone = _user('gone@example.com', 'Employee')
        self.ended = _user('ended@example.com', 'Employee')
        EmployeeProfile.objects.filter(user=self.ended).delete()
        EmployeeProfile.objects.create(user=self.ended, employee_number='E-9901', hire_date=date(2026, 1, 5),
                                       termination_date=timezone.localdate() - timedelta(days=1))
        start = timezone.localdate() - timedelta(days=28)
        for user in (self.worker, self.gone, self.ended):
            checkins.schedule(user=user, start_date=start, manager=self.owner)
        self.gone.is_active = False
        self.gone.save()

    def test_check_in_list_drops_them(self):
        rows = _client(self.owner).get('/api/hiring/checkins/?when=all').data
        self.assertEqual({r['user']['id'] for r in rows}, {self.worker.pk})

    def test_staff_pickers_drop_them(self):
        from apps.hiring.careers import staff_users
        from apps.routines.schedule import _staff_qs

        for qs in (staff_users(), _staff_qs()):
            ids = set(qs.values_list('pk', flat=True))
            self.assertIn(self.worker.pk, ids)
            self.assertNotIn(self.gone.pk, ids)
            self.assertNotIn(self.ended.pk, ids)
        cannot = _client(self.owner).post('/api/hiring/checkins/schedule/', {
            'user': self.ended.pk, 'start_date': str(date.today())}, format='json')
        self.assertEqual(cannot.status_code, 400)


class MeetingPrepTests(MeetingPrivacyTests):
    """Step 3: prep notes for the people running it, the owner picks what shows, highlights, two printouts."""

    def test_prep_notes_never_reach_the_employee(self):
        url = f'/api/hiring/checkins/{self.meeting.pk}/'
        boss = _client(self.boss)
        saved = boss.patch(url, {'prep_notes': 'Late 4 times in November.', 'highlights': 'Clock in by 9:55.'},
                           format='json')
        self.assertEqual(saved.status_code, 200, saved.data)
        self.assertEqual(saved.data['prep_notes'], 'Late 4 times in November.')
        self.assertEqual(_client(self.carrie).get(url).data['prep_notes'], 'Late 4 times in November.')
        mine = _client(self.worker).get('/api/hiring/me/checkins/').data[0]
        self.assertNotIn('prep_notes', mine)
        self.assertNotIn('highlights', mine)  # highlights reach them once it is signed
        self.assertNotIn('Late 4 times', str(mine))

    def test_owner_picks_what_shows(self):
        url = f'/api/hiring/checkins/{self.meeting.pk}/'
        data = _client(self.boss).get(url).data
        areas = data['standard']['areas']
        keys = [q['key'] for q in data['standard']['questions']]
        _client(self.boss).patch(url, {'kind': 'perf'}, format='json')
        data = _client(self.boss).get(url).data
        areas = data['standard']['areas']
        keys = [q['key'] for q in data['standard']['questions']]
        self.assertEqual(keys, ['going_well', 'focus', 'specifics'])
        picked = _client(self.boss).patch(url, {'areas_shown': areas[1:3], 'questions_shown': keys[-1:]},
                                          format='json')
        self.assertEqual(picked.status_code, 200, picked.data)
        self.assertEqual(picked.data['form']['areas'], areas[1:3])
        self.assertEqual([q['key'] for q in picked.data['form']['questions']], keys[-1:])
        self.assertEqual(picked.data['standard']['areas'], areas)  # the standard list stays whole to pick from

    def test_printouts(self):
        import pymupdf

        url = f'/api/hiring/checkins/{self.meeting.pk}/'
        boss = _client(self.boss)
        boss.patch(url, {'prep_notes': 'Private prep line.', 'highlights': 'Clock in by 9:55.',
                         'answers': {'questions': {'expectations': 'Zero late days in December.'}, 'areas': {}}},
                   format='json')

        def text(copy):
            response = boss.get(f'{url}print/?copy={copy}')
            self.assertEqual(response.status_code, 200)
            return ''.join(p.get_text() for p in pymupdf.open(stream=response.content, filetype='pdf'))

        staff = text('staff')
        self.assertIn('Clock in by 9:55.', staff)
        self.assertIn('Zero late days in December.', staff)
        self.assertNotIn('Private prep line.', staff)
        self.assertIn('Private prep line.', text('full'))
        self.assertEqual(_client(self.other_manager).get(f'{url}print/?copy=staff').status_code, 404)
        self.assertIn(_client(self.worker).get(f'{url}print/?copy=staff').status_code, (403, 404))


class MeetingCalendarTests(MeetingPrivacyTests):
    """Outlook-like: free and busy for a day, clashes, Standard marked done, PIP follow-up booked."""

    def test_busy_only_for_people_not_in_it(self):
        day = self.meeting.due_date.isoformat()
        people = f'{self.worker.pk},{self.carrie.pk}'
        other = _client(self.other_manager).get(f'/api/hiring/checkins/availability/?date={day}&people={people}').data
        busy = other[0]['meetings'][0]
        self.assertEqual((busy['title'], busy['id'], busy['kind'], busy['start'], busy['minutes']),
                         ('Busy', None, None, '14:30', 45))
        mine = _client(self.boss).get(f'/api/hiring/checkins/availability/?date={day}&people={people}').data
        self.assertEqual((mine[0]['meetings'][0]['title'], mine[0]['meetings'][0]['id']), ('Attendance', self.meeting.pk))

    def test_clash_is_named(self):
        made = _client(self.other_manager).post('/api/hiring/checkins/meetings/', {
            'user': self.carrie.pk, 'kind': 'standard', 'due_date': self.meeting.due_date.isoformat(),
            'meet_time': '15:00', 'minutes': 30}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        data = _client(self.boss).get(f'/api/hiring/checkins/{self.meeting.pk}/').data
        self.assertEqual(data['clashes'], ['Carrie Test: Busy'])  # 14:30 + 45 min overlaps 15:00, title hidden

    def test_standard_marked_done_and_pip_follow_up(self):
        boss = _client(self.boss)
        made = boss.post('/api/hiring/checkins/meetings/', {
            'user': self.worker.pk, 'kind': 'standard', 'due_date': str(timezone.localdate()), 'topic': 'Weekly'}, format='json')
        done = boss.post(f"/api/hiring/checkins/{made.data['id']}/finish/", {
            'answers': {'questions': {'notes': 'Talked schedule.'}}}, format='json')
        self.assertEqual((done.status_code, done.data['status']), (200, 'done'))
        url = f'/api/hiring/checkins/{self.meeting.pk}/'
        self.assertEqual(boss.post(f'{url}follow-up/', {}, format='json').status_code, 400)  # no date yet
        later = str(timezone.localdate() + timedelta(days=35))
        boss.patch(url, {'follow_up_date': later}, format='json')
        follow = boss.post(f'{url}follow-up/', {}, format='json')
        self.assertEqual(follow.status_code, 201, follow.data)
        self.assertEqual((follow.data['kind'], str(follow.data['due_date']), follow.data['meet_time'],
                          [p['id'] for p in follow.data['invitees']]), ('pip', later, '14:30', [self.carrie.pk]))

    def test_an_invited_employee_sees_it_in_my_meetings_without_prep(self):
        _client(self.boss).patch(f'/api/hiring/checkins/{self.meeting.pk}/', {
            'invitees': [self.carrie.pk, self.bystander.pk], 'prep_notes': 'Secret prep.'}, format='json')
        theirs = _client(self.bystander).get('/api/hiring/me/checkins/').data
        self.assertEqual([r['id'] for r in theirs], [self.meeting.pk])
        self.assertNotIn('Secret prep.', str(theirs))


class NextFreeAndDoneTests(MeetingPrivacyTests):
    """Bill 2026-12-02: the next time we are all on the schedule; signing is optional."""

    def test_next_free_time_needs_everyone_on_shift_and_free(self):
        from datetime import time as t

        from apps.hr.models import ScheduledShift

        day = self.meeting.due_date  # the PIP is 14:30-15:15 for worker, boss, carrie
        for person, start, end in ((self.worker, t(13), t(18)), (self.carrie, t(14), t(16))):
            ScheduledShift.objects.create(employee=person, date=day, start_time=start, end_time=end)
        url = (f'/api/hiring/checkins/next-free/?people={self.worker.pk},{self.carrie.pk},{self.owner.pk}'
               f'&minutes=30&from={day.isoformat()}')
        found = _client(self.boss).get(url).data
        # Carrie starts at 2 and the PIP starts at 2:30, so 2:00-2:30 fits.
        self.assertEqual(found, {'date': day.isoformat(), 'time': '14:00'})
        later = _client(self.boss).get(url.replace('minutes=30', 'minutes=45')).data
        self.assertEqual(later, {'date': day.isoformat(), 'time': '15:15'})  # after the PIP, before Carrie leaves at 4

    def test_perf_marked_done_without_signing(self):
        url = f'/api/hiring/checkins/{self.meeting.pk}/'
        boss = _client(self.boss)
        boss.patch(url, {'kind': 'perf'}, format='json')
        done = boss.post(f'{url}finish/', {'answers': {'questions': {'going_well': 'Fast learner.'}, 'areas': {}}},
                         format='json')
        self.assertEqual((done.status_code, done.data['status']), (200, 'done'), done.data)
        mine = _client(self.worker).get('/api/hiring/me/checkins/').data[0]
        self.assertEqual(mine['answers']['questions']['going_well'], 'Fast learner.')

    def test_none_when_no_shared_shift(self):
        from datetime import time as t

        from apps.hr.models import ScheduledShift

        day = self.meeting.due_date
        ScheduledShift.objects.create(employee=self.worker, date=day, start_time=t(9), end_time=t(10))
        ScheduledShift.objects.create(employee=self.carrie, date=day, start_time=t(11), end_time=t(12))
        url = f'/api/hiring/checkins/next-free/?people={self.worker.pk},{self.carrie.pk}&minutes=30&from={day.isoformat()}'
        self.assertEqual(_client(self.boss).get(url).status_code, 404)


class DateRulesTests(MeetingPrivacyTests):
    def test_no_past_dates(self):
        yesterday = str(timezone.localdate() - timedelta(days=1))
        url = f'/api/hiring/checkins/{self.meeting.pk}/'
        self.assertEqual(_client(self.boss).patch(url, {'due_date': yesterday}, format='json').status_code, 400)
        made = _client(self.boss).post('/api/hiring/checkins/meetings/', {
            'user': self.worker.pk, 'kind': 'standard', 'due_date': yesterday}, format='json')
        self.assertEqual(made.status_code, 400)

    def test_free_back_and_forth(self):
        from datetime import time as t

        from apps.hr.models import ScheduledShift

        day = self.meeting.due_date  # PIP 14:30-15:15 for worker, boss, carrie
        for person in (self.worker, self.carrie):
            ScheduledShift.objects.create(employee=person, date=day, start_time=t(13), end_time=t(18))
        base = (f'/api/hiring/checkins/next-free/?people={self.worker.pk},{self.carrie.pk}&minutes=30'
                f'&from={day.isoformat()}')
        boss = _client(self.boss)
        self.assertEqual(boss.get(f'{base}&at=13:00').data['time'], '13:15')
        self.assertEqual(boss.get(f'{base}&at=14:00').data['time'], '15:15')  # the PIP is in the way
        self.assertEqual(boss.get(f'{base}&at=15:15&back=1').data['time'], '14:00')


class RecordTests(MeetingPrivacyTests):
    """The review's record: call-ins, no-shows, late in, left early (fixed departments only), time fixes, hours."""

    def test_counts_and_rows(self):
        from datetime import datetime, time as t

        from apps.hr.models import CallIn, Department, ScheduledShift, TimeEntry, TimeEntryChange

        retail = Department.objects.get_or_create(slug='retail-operations', defaults={'name': 'Retail ops test'})[0]
        flex = Department.objects.create(name='Processing test', slug='processing-test')
        day = timezone.localdate() - timedelta(days=3)
        flex_day = day - timedelta(days=1)
        tz = timezone.get_current_timezone()
        ScheduledShift.objects.create(employee=self.worker, date=day, department=retail, start_time=t(9), end_time=t(15))
        ScheduledShift.objects.create(employee=self.worker, date=flex_day, department=flex, start_time=t(9), end_time=t(15))
        entry = TimeEntry.objects.create(employee=self.worker, date=day, total_hours=5,
                                         clock_in=timezone.make_aware(datetime.combine(day, t(9, 20)), tz),
                                         clock_out=timezone.make_aware(datetime.combine(day, t(14, 30)), tz))
        TimeEntry.objects.create(employee=self.worker, date=flex_day, total_hours=5,
                                 clock_in=timezone.make_aware(datetime.combine(flex_day, t(10)), tz),
                                 clock_out=timezone.make_aware(datetime.combine(flex_day, t(14)), tz))
        CallIn.objects.create(employee=self.worker, shift_date=day - timedelta(days=5), kind='called_in', reason='Sick')
        CallIn.objects.create(employee=self.worker, shift_date=day - timedelta(days=6), kind='no_show')
        TimeEntryChange.objects.create(entry=entry, action='edited', actor=self.boss, note='Forgot break')
        TimeEntryChange.objects.create(entry=entry, action='approved', actor=self.boss)  # not a fix
        data = _client(self.boss).get(f'/api/hiring/record/?user={self.worker.pk}&days=30').data
        self.assertEqual(data['counts'], {'call_ins': 1, 'no_shows': 1, 'missed': 0, 'late': 1, 'early': 1, 'fixes': 1})
        self.assertEqual(data['rows']['late'][0]['minutes'], 20)
        self.assertEqual(data['rows']['early'][0]['minutes'], 30)
        self.assertEqual(data['hours'], {'worked': 9.2, 'scheduled': 12.0})  # 9:20-2:30 and 10-2, from the punches

    def test_missed_not_logged(self):
        """#249: a scheduled shift that ended with no punch and no call-in is a missed day; today before the shift ends,
        future days, call-in days and deleted punches are handled."""
        from datetime import datetime, time as t
        from unittest import mock

        from apps.hiring.record import record
        from apps.hr.models import CallIn, Department, ScheduledShift, TimeEntry

        dept = Department.objects.create(name='Processing test', slug='processing-test')
        today = timezone.localdate()
        tz = timezone.get_current_timezone()

        def shift(day):
            ScheduledShift.objects.create(employee=self.worker, date=day, department=dept, start_time=t(9), end_time=t(15))

        missed_day, called_day, worked_day, deleted_day = (today - timedelta(days=n) for n in (2, 3, 4, 5))
        for d in (missed_day, called_day, worked_day, deleted_day, today, today + timedelta(days=1)):
            shift(d)
        CallIn.objects.create(employee=self.worker, shift_date=called_day, kind='called_in')
        TimeEntry.objects.create(employee=self.worker, date=worked_day, total_hours=6,
                                 clock_in=timezone.make_aware(datetime.combine(worked_day, t(9)), tz))
        TimeEntry.objects.create(employee=self.worker, date=deleted_day, total_hours=6, deleted_at=timezone.now(),
                                 clock_in=timezone.make_aware(datetime.combine(deleted_day, t(9)), tz))
        start, end = today - timedelta(days=10), today + timedelta(days=1)

        noon = timezone.make_aware(datetime.combine(today, t(12)), tz)
        with mock.patch('django.utils.timezone.now', return_value=noon):
            data = record(self.worker, start, end)
        self.assertEqual(data['counts']['missed'], 2)  # missed_day and the deleted-punch day; not today at noon
        self.assertEqual([r['date'] for r in data['rows']['missed']], [missed_day.isoformat(), deleted_day.isoformat()])
        self.assertEqual(data['rows']['missed'][0]['what'], 'Missed, not logged')
        self.assertIn('Processing test', data['rows']['missed'][0]['detail'])

        evening = timezone.make_aware(datetime.combine(today, t(16)), tz)
        with mock.patch('django.utils.timezone.now', return_value=evening):
            data = record(self.worker, start, end)
        self.assertEqual(data['counts']['missed'], 3)  # today's shift is over now; tomorrow never counts

    def test_staff_cannot_read_a_record(self):
        response = _client(self.bystander).get(f'/api/hiring/record/?user={self.worker.pk}')
        self.assertIn(response.status_code, (403, 404))


class SendInviteTests(MeetingPrivacyTests):
    """Send: a Dash message to everyone in it but the sender (always), email with the calendar file, text (held in dev)."""

    def test_send(self):
        from django.core import mail

        from apps.accounts.models import StaffThreadMember

        mail.outbox.clear()
        response = _client(self.boss).post(f'/api/hiring/checkins/{self.meeting.pk}/send/', {'email': True, 'text': True},
                                           format='json')
        self.assertEqual(response.status_code, 200, response.data)
        result = response.data['result']
        self.assertEqual(result['alerts'], 2)  # the worker and Carrie; never the sender
        for person in (self.worker, self.carrie):
            self.assertTrue(StaffThreadMember.objects.filter(user=person).exists())
        self.assertFalse(StaffThreadMember.objects.filter(user=self.other_manager).exists())
        self.assertIsNotNone(response.data['meeting']['sent_at'])
        self.assertTrue(any(a[0] == 'meeting.ics' for m in mail.outbox for a in m.attachments) or result['emails'] == 2)
        self.assertEqual(_client(self.other_manager).post(f'/api/hiring/checkins/{self.meeting.pk}/send/', {},
                                                          format='json').status_code, 404)


class MyCalendarTests(MeetingPrivacyTests):
    """Home > Calendar: my shifts, store events and only the meetings I am in."""

    def _cal(self, user):
        res = _client(user).get('/api/hr/schedule/my-calendar/')
        self.assertEqual(res.status_code, 200)
        return res.data

    def test_meetings_only_for_people_in_them(self):
        for user, can_open in ((self.worker, False), (self.boss, True), (self.carrie, True)):
            rows = [m for m in self._cal(user)['meetings'] if m['id'] == self.meeting.pk]
            self.assertEqual(len(rows), 1, user.email)
            self.assertEqual(rows[0]['can_open'], can_open, user.email)
        for user in (self.other_manager, self.bystander):
            self.assertNotIn(self.meeting.pk, [m['id'] for m in self._cal(user)['meetings']], user.email)
        mine = [m for m in self._cal(self.worker)['meetings'] if m['id'] == self.meeting.pk][0]
        self.assertEqual((mine['with'], mine['time'], mine['text']), (self.boss.full_name, '14:30', '2:30pm-3:15pm'))

    def test_shifts_and_store_events(self):
        from apps.hr.models import ScheduledShift
        from apps.webstore.models import StoreHoursOverride

        today = timezone.localdate()
        ScheduledShift.objects.create(employee=self.worker, date=today, start_time='09:00', end_time='17:00')
        StoreHoursOverride.objects.create(label='Closed for inventory', date_start=today, date_end=today, closed=True)
        data = self._cal(self.worker)
        self.assertEqual([s['text'] for s in data['shifts']], ['9am-5pm'])
        self.assertEqual([(e['title'], e['text']) for e in data['events']], [('Closed for inventory', 'Closed')])
        self.assertEqual(self._cal(self.bystander)['shifts'], [])
