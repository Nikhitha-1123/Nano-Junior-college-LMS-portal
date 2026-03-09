from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.student_dashboard, name='student_dashboard'),
    path('results/', views.student_results, name='student_results'),
    path('attendance/', views.student_attendance, name='student_attendance'),
    path('classes/', views.student_classes, name='student_classes'),
    path('exams/', views.student_exams, name='student_exams'),
    path('materials/', views.student_materials, name='student_materials'),
    path('assessments/', views.student_assessments, name='student_assessments'),
    path('events/', views.student_events, name='student_events'),
    path('chat/', views.student_chat, name='student_chat'),
    path('chat/create/', views.student_create_chat, name='student_create_chat'),
    path('chat/send/', views.student_send_message, name='student_send_message'),
    path('quiz/<int:assessment_id>/', views.take_quiz, name='take_quiz'),
    path('assignment/<int:assessment_id>/', views.submit_assignment, name='submit_assignment'),
]
