from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.principal_dashboard, name='principal_dashboard'),
    path('search-student/', views.principal_search_student, name='principal_search_student'),
    path('student/<int:student_id>/', views.principal_student_detail, name='principal_student_detail'),
    path('students/', views.principal_all_students, name='principal_all_students'),
    path('faculty/', views.principal_all_faculty, name='principal_all_faculty'),
    path('faculty/<int:faculty_id>/', views.principal_faculty_detail, name='principal_faculty_detail'),
    path('attendance/', views.principal_attendance, name='principal_attendance'),
    path('attendance/dashboard/', views.principal_attendance_dashboard, name='principal_attendance_dashboard'),
    path('attendance/export/', views.principal_attendance_export, name='principal_attendance_export'),
    path('events/', views.principal_events, name='principal_events'),
    path('events/create/', views.principal_create_event, name='principal_create_event'),
    path('events/delete/<int:event_id>/', views.delete_event, name='delete_event'),
    
    # Admin Setup URLs
    path('setup/', views.admin_setup, name='admin_setup'),
    path('setup/streams/', views.manage_streams, name='manage_streams'),
    path('setup/streams/delete/<int:stream_id>/', views.delete_stream, name='delete_stream'),
    path('setup/subjects/delete/<int:subject_id>/', views.delete_subject, name='delete_subject'),
    path('setup/grades/', views.manage_grades, name='manage_grades'),
    path('setup/grades/delete/<int:grade_id>/', views.delete_grade, name='delete_grade'),
    path('setup/sections/delete/<int:section_id>/', views.delete_section, name='delete_section'),
    path('setup/faculty/add/', views.add_faculty, name='add_faculty'),
    path('setup/students/add/', views.add_students, name='add_students'),
    path('setup/subjects/assign/', views.assign_subjects, name='assign_subjects'),
    
    # Edit/Delete URLs
    path('students/edit/<int:student_id>/', views.edit_student, name='edit_student'),
    path('students/delete/<int:student_id>/', views.delete_student, name='delete_student'),
    path('faculty/edit/<int:faculty_id>/', views.edit_faculty, name='edit_faculty'),
    path('faculty/delete/<int:faculty_id>/', views.delete_faculty, name='delete_faculty'),
]
