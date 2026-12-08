"""Department projects (#268): the owner applies directly, staff ask, ticking a task needs no request."""
from datetime import timedelta

from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.projects.models import Project, ProjectRequest, ProjectTask


def _user(email, group='Employee', superuser=False):
    u = User.objects.create_user(email=email, first_name=email.split('@')[0].title(), last_name='T',
                                 password='pw-123456')
    if group:
        u.groups.add(Group.objects.get_or_create(name=group)[0])
    if superuser:
        u.is_superuser = True
        u.save()
    return u


def _body(**extra):
    body = {
        'name': 'Rearrange the furniture floor',
        'description': 'Sofas by the door',
        'department': 'retail',
        'target_date': (timezone.localdate() + timedelta(days=7)).isoformat(),
        'priority': 'high',
        'tasks': [{'text': 'Measure'}, {'text': 'Move sofas'}],
    }
    body.update(extra)
    return body


class ProjectsTests(TestCase):
    def setUp(self):
        self.owner = _user('bill@example.com', group=None, superuser=True)
        self.staff = _user('sam@example.com')
        self.other = _user('alex@example.com')
        self.client = APIClient()

    def as_(self, user):
        self.client.force_authenticate(user)
        return self.client

    def test_owner_adds_directly(self):
        r = self.as_(self.owner).post('/api/projects/', _body(person_id=self.staff.id), format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()['applied'])
        project = Project.objects.get()
        self.assertEqual(project.person, self.staff)
        self.assertEqual([t.text for t in project.tasks.all()], ['Measure', 'Move sofas'])
        self.assertFalse(ProjectRequest.objects.exists())

    def test_staff_add_is_a_request_until_approved(self):
        r = self.as_(self.staff).post('/api/projects/', _body(note='We need room'), format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertFalse(r.json()['applied'])
        self.assertFalse(Project.objects.exists())
        req = ProjectRequest.objects.get()
        self.assertEqual((req.action, req.status, req.note), ('add', 'pending', 'We need room'))

        # Staff cannot answer it.
        r = self.as_(self.other).post(f'/api/projects/requests/{req.id}/decide/', {'approve': True}, format='json')
        self.assertEqual(r.status_code, 403)

        r = self.as_(self.owner).post(f'/api/projects/requests/{req.id}/decide/', {'approve': True}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        project = Project.objects.get()
        self.assertEqual(project.name, 'Rearrange the furniture floor')
        self.assertEqual(project.created_by, self.staff)
        req.refresh_from_db()
        self.assertEqual((req.status, req.project_id, req.decided_by), ('approved', project.id, self.owner))

    def test_staff_edit_keeps_ticks_and_applies_on_approve(self):
        self.as_(self.owner).post('/api/projects/', _body(), format='json')
        project = Project.objects.get()
        measure, move = project.tasks.all()
        # Anyone ticks directly, no request.
        r = self.as_(self.staff).post(f'/api/projects/tasks/{measure.id}/', {'done': True}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()['done'])
        self.assertFalse(ProjectRequest.objects.exists())

        body = _body(name='Furniture floor', tasks=[{'id': measure.id, 'text': 'Measure twice'}, {'text': 'Paint'}])
        r = self.as_(self.staff).put(f'/api/projects/{project.id}/', body, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        project.refresh_from_db()
        self.assertEqual(project.name, 'Rearrange the furniture floor')  # unchanged until approved
        req = ProjectRequest.objects.get()
        self.assertEqual(req.action, 'edit')

        listing = self.as_(self.owner).get('/api/projects/requests/?status=pending').json()
        self.assertEqual(listing['requests'][0]['current']['name'], 'Rearrange the furniture floor')
        self.assertEqual(listing['requests'][0]['proposed']['name'], 'Furniture floor')

        self.as_(self.owner).post(f'/api/projects/requests/{req.id}/decide/', {'approve': True}, format='json')
        project.refresh_from_db()
        self.assertEqual(project.name, 'Furniture floor')
        tasks = list(project.tasks.all())
        self.assertEqual([t.text for t in tasks], ['Measure twice', 'Paint'])
        self.assertIsNotNone(tasks[0].done_at)  # the tick survived the edit
        self.assertFalse(ProjectTask.objects.filter(pk=move.pk).exists())
        req.refresh_from_db()
        self.assertEqual(req.before['name'], 'Rearrange the furniture floor')

    def test_staff_delete_denied_keeps_project(self):
        self.as_(self.owner).post('/api/projects/', _body(), format='json')
        project = Project.objects.get()
        r = self.as_(self.staff).post(f'/api/projects/{project.id}/delete/', {'note': 'Done already'}, format='json')
        self.assertEqual(r.status_code, 201)
        req = ProjectRequest.objects.get()
        r = self.as_(self.owner).post(f'/api/projects/requests/{req.id}/decide/',
                                      {'approve': False, 'reply': 'Keep it'}, format='json')
        self.assertEqual(r.json()['status'], 'denied')
        self.assertTrue(Project.objects.filter(pk=project.pk).exists())
        # Answered once only.
        r = self.as_(self.owner).post(f'/api/projects/requests/{req.id}/decide/', {'approve': True}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_staff_delete_approved_removes_project(self):
        self.as_(self.owner).post('/api/projects/', _body(), format='json')
        project = Project.objects.get()
        self.as_(self.staff).post(f'/api/projects/{project.id}/delete/', {}, format='json')
        req = ProjectRequest.objects.get()
        self.as_(self.owner).post(f'/api/projects/requests/{req.id}/decide/', {'approve': True}, format='json')
        self.assertFalse(Project.objects.exists())
        req.refresh_from_db()
        self.assertEqual((req.status, req.title, req.before['name']), ('approved', project.name, project.name))

    def test_owner_deletes_directly(self):
        self.as_(self.owner).post('/api/projects/', _body(), format='json')
        project = Project.objects.get()
        r = self.as_(self.owner).post(f'/api/projects/{project.id}/delete/', {}, format='json')
        self.assertTrue(r.json()['applied'])
        self.assertFalse(Project.objects.exists())

    def test_withdraw_only_by_asker(self):
        self.as_(self.staff).post('/api/projects/', _body(), format='json')
        req = ProjectRequest.objects.get()
        r = self.as_(self.other).post(f'/api/projects/requests/{req.id}/withdraw/', {}, format='json')
        self.assertEqual(r.status_code, 400)
        r = self.as_(self.staff).post(f'/api/projects/requests/{req.id}/withdraw/', {}, format='json')
        self.assertEqual(r.json()['status'], 'withdrawn')

    def test_summary_counts_open_late_next_and_waiting(self):
        today = timezone.localdate()
        Project.objects.create(name='Late', department='buying', target_date=today - timedelta(days=2))
        Project.objects.create(name='Soon', department='buying', target_date=today + timedelta(days=3))
        Project.objects.create(name='Later', department='buying', target_date=today + timedelta(days=9))
        Project.objects.create(name='Finished', department='buying', done_at=timezone.now())
        self.as_(self.staff).post('/api/projects/', _body(department='buying'), format='json')
        data = self.as_(self.staff).get('/api/projects/').json()
        self.assertFalse(data['is_owner'])
        buying = next(d for d in data['departments'] if d['key'] == 'buying')
        self.assertEqual(buying, {
            'key': 'buying', 'label': 'Buying', 'open': 3, 'late': 1,
            'next_target': (today + timedelta(days=3)).isoformat(), 'waiting': 1,
        })
        self.assertEqual([p['name'] for p in data['projects']][-1], 'Finished')  # done projects last
        self.assertEqual(data['waiting'], 1)
        self.assertIn(self.staff.id, [p['id'] for p in data['people']])

    def test_bad_input(self):
        r = self.as_(self.owner).post('/api/projects/', _body(name=' '), format='json')
        self.assertEqual(r.status_code, 400)
        r = self.as_(self.owner).post('/api/projects/', _body(department='office'), format='json')
        self.assertEqual(r.status_code, 400)
        r = self.as_(self.owner).post('/api/projects/', _body(target_date='soon'), format='json')
        self.assertEqual(r.status_code, 400)

    def test_customers_are_kept_out(self):
        customer = _user('cust@example.com', group='Customer')
        r = self.as_(customer).get('/api/projects/')
        self.assertEqual(r.status_code, 403)

    def test_owner_page_lists_waiting_requests(self):
        from apps.core.services.owner_page import needs_you

        self.as_(self.staff).post('/api/projects/', _body(), format='json')
        item = next(i for i in needs_you()['items'] if i['key'] == 'project_requests')
        self.assertEqual(item['count'], 1)
        self.assertIn('Rearrange', item['detail'])
