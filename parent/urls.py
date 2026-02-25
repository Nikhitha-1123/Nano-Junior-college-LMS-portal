from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.parent_dashboard, name='parent_dashboard'),
    path('child/<int:child_id>/results/', views.parent_child_results, name='parent_child_results'),
    path('child/<int:child_id>/attendance/', views.parent_child_attendance, name='parent_child_attendance'),
    path('events/', views.parent_events, name='parent_events'),
]
