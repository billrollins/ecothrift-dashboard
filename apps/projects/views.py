"""Department projects API (`/api/projects/`, Dash Update #268). Everyone on the team sees every project and request.
The owner's add, edit and delete apply; anyone else's becomes a request the owner approves or denies. Ticking a task
applies for everyone."""
from __future__ import annotations

from collections import Counter

from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsTeamMember

from . import services
from .models import Project, ProjectRequest, ProjectTask

TEAM = [IsAuthenticated, IsTeamMember]


def _err(message: str, status: int = 400) -> Response:
    return Response({'detail': message}, status=status)


def _projects():
    return Project.objects.select_related('person', 'created_by').prefetch_related('tasks__done_by')


def _saved(request, project, req) -> Response:
    today = timezone.localdate()
    if req is not None:
        return Response({'applied': False, 'request': services.request_payload(req)}, status=201)
    project = _projects().get(pk=project.pk)
    return Response({'applied': True, 'project': services.project_payload(project, today=today)})


@api_view(['GET', 'POST'])
@permission_classes(TEAM)
def projects_view(request):
    """GET: every project, the per-department summary for the Store cards, and the people a project can name.
    POST: add a project (the owner) or ask to add one (anyone else)."""
    if request.method == 'POST':
        try:
            project, req = services.save(user=request.user, project=None, data=request.data,
                                         note=request.data.get('note') or '')
        except services.ProjectError as exc:
            return _err(str(exc))
        return _saved(request, project, req)

    today = timezone.localdate()
    projects = sorted(_projects(), key=services.sort_key)
    pending = list(ProjectRequest.objects.filter(status=ProjectRequest.PENDING).values_list('project_id', 'department'))
    by_project = Counter(pid for pid, _ in pending if pid)
    by_dept = Counter(dept for _, dept in pending)
    return Response({
        'is_owner': services.is_owner(request.user),
        'today': today.isoformat(),
        'departments': services.summary(projects, by_dept, today),
        'projects': [services.project_payload(p, today=today, waiting=by_project.get(p.id, 0)) for p in projects],
        'people': [{'id': u.id, 'name': services.display_name(u)} for u in services.staff_people()],
        'waiting': len(pending),
    })


@api_view(['PUT'])
@permission_classes(TEAM)
def project_detail(request, pk):
    """Edit a project (the owner) or ask to (anyone else). The body is the whole project, tasks included."""
    project = Project.objects.filter(pk=pk).first()
    if not project:
        return _err('No such project.', 404)
    try:
        project, req = services.save(user=request.user, project=project, data=request.data,
                                     note=request.data.get('note') or '')
    except services.ProjectError as exc:
        return _err(str(exc))
    return _saved(request, project, req)


@api_view(['POST'])
@permission_classes(TEAM)
def project_delete(request, pk):
    """Delete a project (the owner) or ask to (anyone else, with an optional `note`)."""
    project = Project.objects.prefetch_related('tasks').select_related('person').filter(pk=pk).first()
    if not project:
        return _err('No such project.', 404)
    req = services.delete(user=request.user, project=project, note=request.data.get('note') or '')
    if req is None:
        return Response({'applied': True})
    return Response({'applied': False, 'request': services.request_payload(req)}, status=201)


@api_view(['POST'])
@permission_classes(TEAM)
def task_done(request, pk):
    """`done`: true or false. Anyone on the team; no request."""
    task = ProjectTask.objects.select_related('project').filter(pk=pk).first()
    if not task:
        return _err('No such task.', 404)
    task = services.set_task_done(user=request.user, task=task, done=bool(request.data.get('done')))
    return Response({'id': task.id, 'done': task.done_at is not None,
                     'done_by_name': services.display_name(task.done_by) if task.done_at else ''})


@api_view(['GET'])
@permission_classes(TEAM)
def requests_view(request):
    """Every request, newest first (`?status=pending` for the waiting ones)."""
    qs = ProjectRequest.objects.select_related('project', 'requested_by', 'decided_by').prefetch_related(
        'project__tasks', 'project__person',
    )
    status = request.query_params.get('status')
    if status in dict(ProjectRequest.STATUS_CHOICES):
        qs = qs.filter(status=status)
    return Response({
        'is_owner': services.is_owner(request.user),
        'requests': [services.request_payload(r) for r in qs[:200]],
    })


@api_view(['POST'])
@permission_classes(TEAM)
def request_decide(request, pk):
    """The owner only: `approve` true (it applies) or false (denied), with an optional `reply`."""
    if not services.is_owner(request.user):
        return _err('Only the owner answers project requests.', 403)
    req = ProjectRequest.objects.filter(pk=pk).first()
    if not req:
        return _err('No such request.', 404)
    try:
        req = services.decide(req, user=request.user, approve=bool(request.data.get('approve')),
                              reply=request.data.get('reply') or '')
    except services.ProjectError as exc:
        return _err(str(exc))
    return Response(services.request_payload(req))


@api_view(['POST'])
@permission_classes(TEAM)
def request_withdraw(request, pk):
    req = ProjectRequest.objects.filter(pk=pk).first()
    if not req:
        return _err('No such request.', 404)
    try:
        req = services.withdraw(req, user=request.user)
    except services.ProjectError as exc:
        return _err(str(exc))
    return Response(services.request_payload(req))
