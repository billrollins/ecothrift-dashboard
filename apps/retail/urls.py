from django.urls import path

from . import views

urlpatterns = [
    path('attention/', views.attention_view),
    path('attention/count/', views.attention_count_view),
    path('attention/act/', views.attention_act_view),
    path('attention/undo/', views.attention_undo_view),
    path('choose/', views.choose_view),
    path('choose/switch/', views.choose_switch_view),
]
