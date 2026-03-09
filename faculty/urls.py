from django.urls import path
from . import views_updated as views

urlpatterns = [
    path('dashboard/', views.faculty_dashboard, name='faculty_dashboard'),
    path('students/', views.faculty_students, name='faculty_students'),
    path('student/<int:student_id>/', views.faculty_student_detail, name='faculty_student_detail'),
    path('attendance/', views.faculty_take_attendance, name='faculty_attendance'),
    path('assessments/', views.faculty_assessments, name='faculty_assessments'),
    path('assessments/create/', views.faculty_create_assessment, name='faculty_create_assessment'),
    path('assessments/<int:assessment_id>/edit/', views.edit_assessment, name='edit_assessment'),
    path('assessments/<int:assessment_id>/delete/', views.delete_assessment, name='delete_assessment'),
    path('assessments/<int:assessment_id>/students/', views.assessment_students, name='assessment_students'),
    path('assessments/<int:assessment_id>/grade/<int:student_id>/', views.grade_student, name='grade_student'),
    path('assessments/<int:assessment_id>/questions/', views.manage_questions, name='manage_questions'),
    path('assessments/<int:assessment_id>/questions/add/', views.add_question, name='add_question'),
    path('questions/<int:question_id>/edit/', views.edit_question, name='edit_question'),
    path('questions/<int:question_id>/delete/', views.delete_question, name='delete_question'),
    path('results/', views.faculty_results, name='faculty_results'),
    path('results/add/', views.faculty_add_result, name='faculty_add_result'),
    path('classes/', views.faculty_classes, name='faculty_classes'),
    path('materials/', views.faculty_materials, name='faculty_materials'),
    path('materials/upload/', views.faculty_upload_material, name='faculty_upload_material'),
    path('events/', views.faculty_events, name='faculty_events'),
    path('chat/', views.faculty_chat, name='faculty_chat'),
    path('chat/create/', views.faculty_create_chat, name='faculty_create_chat'),
    path('chat/send/', views.faculty_send_message, name='faculty_send_message'),
]
