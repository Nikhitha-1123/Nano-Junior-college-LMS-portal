from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.faculty_dashboard, name='faculty_dashboard'),
    path('students/', views.faculty_students, name='faculty_students'),
    path('student/<int:student_id>/', views.faculty_student_detail, name='faculty_student_detail'),
    path('attendance/', views.faculty_attendance, name='faculty_attendance'),
    path('attendance/take/', views.faculty_take_attendance, name='faculty_take_attendance'),
    path('assessments/', views.faculty_assessments, name='faculty_assessments'),
    path('assessments/create/', views.faculty_create_assessment, name='faculty_create_assessment'),
    path('results/', views.faculty_results, name='faculty_results'),
    path('results/add/', views.faculty_add_result, name='faculty_add_result'),
    path('classes/', views.faculty_classes, name='faculty_classes'),
    path('materials/', views.faculty_materials, name='faculty_materials'),
    path('materials/upload/', views.faculty_upload_material, name='faculty_upload_material'),
    path('events/', views.faculty_events, name='faculty_events'),
]
