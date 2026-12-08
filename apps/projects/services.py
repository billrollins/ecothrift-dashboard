"""Department projects: save, delete, tick, requests and the per-department summary (Dash Update #268).

The owner (superuser) applies changes directly. Anyone else on the team gets a ``ProjectRequest`` instead, holding the
project as it would be; approving applies it. Ticking a task done or not done applies for everyone (Bill 2026-12-08)."""
from __future__ import annotations

from datetime import date

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import User

from .models import (
    DEPARTMENT_CHOICES,
    NORMAL,
    PRIORITY_CHOICES,
    PRIORITY_RANK,
    Project,
    ProjectRequest,
    ProjectTask,
)

DEPARTMENTS = dict(DEPARTMENT_CHOICES)
PRIORITIES = dict(PRIORITY_CHOICES)
MAX_TASKS = 100
STAFF_GROUPS = ('Employee', 'Manager', 'Admin')


class ProjectError(Exception):
    """A change that cannot be made; the message is shown to the person."""


def is_owner(user) -> bool:
    return bool(user and user.is_authenticated and user.is_superuser)


def display_name(user) -> str:
    if not user:
        return ''
    return (user.full_name or '').strip() or user.email


def staff_people():
    """Who a project can name: active team logins (owner included), by first name."""
    group_q = Q()
    for g in STAFF_GROUPS:
        group_q |= Q(groups__name__iexact=g)
    return (
        User.objects.filter(is_active=True).filter(Q(is_superuser=True) | group_q)
        .distinct().order_by('first_name', 'last_name')
    )


# ── Shapes ──────────────────────────────────────────────────────────────────


def snapshot(project: Project) -> dict:
    """The project in the same shape as a request's ``proposed``, plus each task's done state."""
    return {
        'name': project.name,
        'description': project.description,
        'department': project.department,
        'person_id': project.person_id,
        'person_name': display_name(project.person),
        'target_date': project.target_date.isoformat() if project.target_date else None,
        'priority': project.priority,
        'done': project.done_at is not None,
        'tasks': [{'id': t.id, 'text': t.text, 'done': t.done_at is not None} for t in project.tasks.all()],
    }


def project_payload(project: Project, *, today: date, waiting: int = 0) -> dict:
    tasks = list(project.tasks.all())
    open_late = project.done_at is None and project.target_date is not None and project.target_date < today
    return {
        'id': project.id,
        'name': project.name,
        'description': project.description,
        'department': project.department,
        'person_id': project.person_id,
        'person_name': display_name(project.person),
        'target_date': project.target_date.isoformat() if project.target_date else None,
        'priority': project.priority,
        'done': project.done_at is not None,
        'done_at': project.done_at.isoformat() if project.done_at else None,
        'late': open_late,
        'tasks': [
            {
                'id': t.id,
                'text': t.text,
                'done': t.done_at is not None,
                'done_by_name': display_name(t.done_by) if t.done_at else '',
            }
            for t in tasks
        ],
        'tasks_done': sum(1 for t in tasks if t.done_at),
        'waiting_requests': waiting,
        'created_by_name': display_name(project.created_by),
        'updated_at': project.updated_at.isoformat(),
    }


def sort_key(project: Project):
    """Open first; then priority (High first); then the nearest target date (no date last); then oldest."""
    return (
        project.done_at is not None,
        PRIORITY_RANK.get(project.priority, 1),
        project.target_date or date.max,
        project.id,
    )


def summary(projects: list[Project], waiting_by_dept: dict[str, int], today: date) -> list[dict]:
    """One line per Store card: open projects, how many are past their target, the next target date, and waiting
    requests."""
    out = []
    for key, label in DEPARTMENT_CHOICES:
        open_ = [p for p in projects if p.department == key and p.done_at is None]
        dates = sorted(p.target_date for p in open_ if p.target_date and p.target_date >= today)
        out.append({
            'key': key,
            'label': label,
            'open': len(open_),
            'late': sum(1 for p in open_ if p.target_date and p.target_date < today),
            'next_target': dates[0].isoformat() if dates else None,
            'waiting': waiting_by_dept.get(key, 0),
        })
    return out


def request_payload(req: ProjectRequest) -> dict:
    current = None
    if req.status == ProjectRequest.PENDING and req.project_id and req.project is not None:
        current = snapshot(req.project)
    proposed = dict(req.proposed or {})
    if proposed.get('person_id'):
        person = User.objects.filter(pk=proposed['person_id']).first()
        proposed['person_name'] = display_name(person)
    return {
        'id': req.id,
        'action': req.action,
        'project_id': req.project_id,
        'department': req.department,
        'title': req.title,
        'proposed': proposed,
        'before': req.before,
        'current': current,
        'note': req.note,
        'status': req.status,
        'requested_by_id': req.requested_by_id,
        'requested_by_name': display_name(req.requested_by),
        'created_at': req.created_at.isoformat(),
        'decided_by_name': display_name(req.decided_by),
        'decided_at': req.decided_at.isoformat() if req.decided_at else None,
        'reply': req.reply,
    }


# ── Checking what was sent ──────────────────────────────────────────────────


def clean(data) -> dict:
    """The project as sent, checked: the shape stored on a request and applied by ``apply``."""
    if not isinstance(data, dict):
        raise ProjectError('Send the project as an object.')
    name = str(data.get('name') or '').strip()
    if not name:
        raise ProjectError('Give the project a name.')
    if len(name) > 200:
        raise ProjectError('Keep the name under 200 characters.')
    department = str(data.get('department') or '').strip()
    if department not in DEPARTMENTS:
        raise ProjectError('Pick a department.')
    priority = str(data.get('priority') or NORMAL).strip()
    if priority not in PRIORITIES:
        raise ProjectError('Pick High, Normal or Low.')
    target = data.get('target_date') or None
    if target:
        try:
            target = date.fromisoformat(str(target)[:10]).isoformat()
        except ValueError as exc:
            raise ProjectError('The target date is not a date.') from exc
    person_id = data.get('person_id') or None
    if person_id is not None:
        try:
            person_id = int(person_id)
        except (TypeError, ValueError) as exc:
            raise ProjectError('Pick a person from the list.') from exc
        if not staff_people().filter(pk=person_id).exists():
            raise ProjectError('Pick a person from the list.')
    raw_tasks = data.get('tasks') or []
    if not isinstance(raw_tasks, list):
        raise ProjectError('Tasks must be a list.')
    tasks = []
    for row in raw_tasks:
        row = row if isinstance(row, dict) else {'text': row}
        text = str(row.get('text') or '').strip()
        if not text:
            continue
        if len(text) > 300:
            raise ProjectError('Keep each task under 300 characters.')
        task_id = str(row.get('id') or '')
        tasks.append({'id': int(task_id) if task_id.isdigit() else None, 'text': text})
    if len(tasks) > MAX_TASKS:
        raise ProjectError(f'Keep it to {MAX_TASKS} tasks.')
    return {
        'name': name,
        'description': str(data.get('description') or '').strip(),
        'department': department,
        'person_id': person_id,
        'target_date': target,
        'priority': priority,
        'done': bool(data.get('done')),
        'tasks': tasks,
    }


# ── Applying ────────────────────────────────────────────────────────────────


@transaction.atomic
def apply(project: Project | None, data: dict, *, user) -> Project:
    """Write a cleaned project. Tasks keep their done state; a task left out is removed, one without an id is added."""
    now = timezone.now()
    if project is None:
        project = Project(created_by=user)
    project.name = data['name']
    project.description = data['description']
    project.department = data['department']
    project.person_id = data['person_id']
    project.target_date = date.fromisoformat(data['target_date']) if data['target_date'] else None
    project.priority = data['priority']
    if data['done'] and project.done_at is None:
        project.done_at = now
    elif not data['done']:
        project.done_at = None
    project.save()

    existing = {t.id: t for t in project.tasks.all()}
    keep = set()
    for position, row in enumerate(data['tasks']):
        task = existing.get(row['id']) if row['id'] else None
        if task is None:
            ProjectTask.objects.create(project=project, text=row['text'], position=position)
            continue
        keep.add(task.id)
        if task.text != row['text'] or task.position != position:
            task.text = row['text']
            task.position = position
            task.save(update_fields=['text', 'position'])
    gone = [tid for tid in existing if tid not in keep]
    if gone:
        ProjectTask.objects.filter(pk__in=gone).delete()
    return project


def save(*, user, project: Project | None, data, note: str = '') -> tuple[Project | None, ProjectRequest | None]:
    """The owner's save applies; anyone else's becomes a request. Returns (project, None) or (None, request)."""
    cleaned = clean(data)
    if is_owner(user):
        return apply(project, cleaned, user=user), None
    req = ProjectRequest.objects.create(
        action=ProjectRequest.EDIT if project else ProjectRequest.ADD,
        project=project,
        department=cleaned['department'],
        title=cleaned['name'] if not project else project.name,
        proposed=cleaned,
        note=str(note or '').strip()[:300],
        requested_by=user,
    )
    return None, req


def delete(*, user, project: Project, note: str = '') -> ProjectRequest | None:
    """The owner's delete removes the project; anyone else's becomes a request."""
    if is_owner(user):
        project.delete()
        return None
    return ProjectRequest.objects.create(
        action=ProjectRequest.DELETE,
        project=project,
        department=project.department,
        title=project.name,
        before=snapshot(project),
        note=str(note or '').strip()[:300],
        requested_by=user,
    )


def set_task_done(*, user, task: ProjectTask, done: bool) -> ProjectTask:
    """Anyone on the team ticks a task done or not done; no request (Bill 2026-12-08)."""
    if done and task.done_at is None:
        task.done_at = timezone.now()
        task.done_by = user
        task.save(update_fields=['done_at', 'done_by'])
    elif not done and task.done_at is not None:
        task.done_at = None
        task.done_by = None
        task.save(update_fields=['done_at', 'done_by'])
    return task


@transaction.atomic
def decide(req: ProjectRequest, *, user, approve: bool, reply: str = '') -> ProjectRequest:
    """The owner answers a waiting request. Approving applies it."""
    req = ProjectRequest.objects.select_for_update().get(pk=req.pk)
    if req.status != ProjectRequest.PENDING:
        raise ProjectError('That request was already answered.')
    if approve:
        if req.action == ProjectRequest.ADD:
            project = apply(None, clean(req.proposed), user=req.requested_by or user)
            req.project = project
        else:
            project = Project.objects.filter(pk=req.project_id).first() if req.project_id else None
            if project is None:
                raise ProjectError('That project was deleted, so this request cannot be applied. Deny it instead.')
            req.before = snapshot(project)
            if req.action == ProjectRequest.EDIT:
                apply(project, clean(req.proposed), user=user)
            else:
                project.delete()
                req.project = None
    req.status = ProjectRequest.APPROVED if approve else ProjectRequest.DENIED
    req.decided_by = user
    req.decided_at = timezone.now()
    req.reply = str(reply or '').strip()[:300]
    req.save()
    return req


def withdraw(req: ProjectRequest, *, user) -> ProjectRequest:
    if req.requested_by_id != getattr(user, 'id', None):
        raise ProjectError('Only the person who asked can withdraw it.')
    if req.status != ProjectRequest.PENDING:
        raise ProjectError('That request was already answered.')
    req.status = ProjectRequest.WITHDRAWN
    req.decided_at = timezone.now()
    req.save(update_fields=['status', 'decided_at'])
    return req


def waiting_count() -> int:
    return ProjectRequest.objects.filter(status=ProjectRequest.PENDING).count()
