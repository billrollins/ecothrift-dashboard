from django.contrib import admin

from .models import Project, ProjectRequest, ProjectTask


class TaskInline(admin.TabularInline):
    model = ProjectTask
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'priority', 'target_date', 'done_at')
    list_filter = ('department', 'priority')
    inlines = [TaskInline]


@admin.register(ProjectRequest)
class ProjectRequestAdmin(admin.ModelAdmin):
    list_display = ('title', 'action', 'department', 'status', 'requested_by', 'created_at')
    list_filter = ('status', 'action', 'department')
