"""Department projects (Dash Update #268, Bill 2026-12-08): "a place to set projects and have the teams find them".

A project belongs to one of the four Store tab department cards, has an optional person, a target date, a priority the
owner sets, and an ordered list of tasks. The owner adds, edits and deletes directly; anyone else's add, edit or delete
is a ``ProjectRequest`` the owner approves (it applies) or denies. Ticking a task done needs no request (Bill: "staff
tick tasks directly"). No time tracking (Bill: simplicity wins)."""
from django.conf import settings
from django.db import models

# The Store tab's department cards (DashboardDepartmentGoal keys). HR has no Buying department, so projects use these.
BUYING = 'buying'
PROCESSING = 'processing'
RESTORATION = 'restoration'
RETAIL = 'retail'
DEPARTMENT_CHOICES = [
    (BUYING, 'Buying'),
    (PROCESSING, 'Processing'),
    (RESTORATION, 'Restoration'),
    (RETAIL, 'Retail'),
]

HIGH = 'high'
NORMAL = 'normal'
LOW = 'low'
PRIORITY_CHOICES = [(HIGH, 'High'), (NORMAL, 'Normal'), (LOW, 'Low')]
PRIORITY_RANK = {HIGH: 0, NORMAL: 1, LOW: 2}


class Project(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES, db_index=True)
    person = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
        help_text='Who owns it in the department; may be settled later.',
    )
    target_date = models.DateField(null=True, blank=True)
    priority = models.CharField(max_length=8, choices=PRIORITY_CHOICES, default=NORMAL)
    done_at = models.DateTimeField(null=True, blank=True, help_text='Set when the project is marked done.')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['department', 'target_date', 'id']

    def __str__(self):
        return f'{self.get_department_display()}: {self.name}'


class ProjectTask(models.Model):
    """One step of a project, in order; done or not done."""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='tasks')
    text = models.CharField(max_length=300)
    position = models.PositiveIntegerField(default=0)
    done_at = models.DateTimeField(null=True, blank=True)
    done_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )

    class Meta:
        ordering = ['position', 'id']

    def __str__(self):
        return self.text


class ProjectRequest(models.Model):
    """A staff add, edit or delete waiting on the owner, with what would change (the ``ScheduleRequest`` pattern:
    pending, then approved or denied with a reply, or withdrawn by the person who asked)."""

    ADD = 'add'
    EDIT = 'edit'
    DELETE = 'delete'
    ACTION_CHOICES = [(ADD, 'Add'), (EDIT, 'Edit'), (DELETE, 'Delete')]
    PENDING = 'pending'
    APPROVED = 'approved'
    DENIED = 'denied'
    WITHDRAWN = 'withdrawn'
    STATUS_CHOICES = [(PENDING, 'Waiting'), (APPROVED, 'Approved'), (DENIED, 'Denied'), (WITHDRAWN, 'Withdrawn')]

    action = models.CharField(max_length=8, choices=ACTION_CHOICES)
    project = models.ForeignKey(Project, on_delete=models.SET_NULL, null=True, blank=True, related_name='requests')
    department = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES, db_index=True)
    title = models.CharField(max_length=200, help_text='The project name when asked (kept after a delete).')
    proposed = models.JSONField(
        default=dict, blank=True,
        help_text='Add and edit: the project as it would be {name, description, department, person_id, target_date, '
                  'priority, done, tasks: [{id, text}]}. Empty for a delete.',
    )
    before = models.JSONField(
        null=True, blank=True,
        help_text='The project as it was when the request was answered (approved) or asked (delete); null for an add.',
    )
    note = models.CharField(max_length=300, blank=True, default='', help_text='Why, from the person asking.')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING, db_index=True)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    reply = models.CharField(max_length=300, blank=True, default='', help_text="The owner's answer.")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.action} {self.title} ({self.status})'
