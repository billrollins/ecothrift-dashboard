from django.urls import path

from . import views

urlpatterns = [
    path('state/', views.state, name='lightbox-state'),
    path('items/', views.items, name='lightbox-items'),
    path('items/<int:pk>/', views.item_detail, name='lightbox-item'),
    path('items/<int:pk>/more/', views.item_more, name='lightbox-item-more'),
    path('items/<int:pk>/verdict/', views.item_verdict, name='lightbox-item-verdict'),
    path('items/<int:pk>/drop/', views.item_drop, name='lightbox-item-drop'),
    path('lines/', views.lines, name='lightbox-lines'),
    path('results/', views.result_numbers, name='lightbox-results'),
    # V2: Print (one unit checked in, its tag sent to a desk computer's printer) and Print for phones on the desk.
    path('items/<int:pk>/print/', views.item_print, name='lightbox-item-print'),
    path('print/stations/', views.print_stations, name='lightbox-print-stations'),
    path('print/heartbeat/', views.print_heartbeat, name='lightbox-print-heartbeat'),
    path('print/jobs/<int:pk>/done/', views.print_job_done, name='lightbox-print-job-done'),
]
