from django.urls import path

from . import views

urlpatterns = [
    path('', views.projects_view, name='projects'),
    path('<int:pk>/', views.project_detail, name='project-detail'),
    path('<int:pk>/delete/', views.project_delete, name='project-delete'),
    path('tasks/<int:pk>/', views.task_done, name='project-task-done'),
    path('requests/', views.requests_view, name='project-requests'),
    path('requests/<int:pk>/decide/', views.request_decide, name='project-request-decide'),
    path('requests/<int:pk>/withdraw/', views.request_withdraw, name='project-request-withdraw'),
]
