from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.utils import timezone
from django.contrib import messages
from django.db import models
from accounts.models import StudentProfile
from accounts.decorators import student_required
from academics.models import Event, ClassSchedule, StudentFeePayment
from assessments.models import Assessment, StudentAssessment, Result, AssessmentQuestion
from attendance.models import Attendance, AttendanceSummary
from materials.models import StudyMaterial
from chat.models import ChatRoom, Message


@login_required
@student_required
def student_dashboard(request):
    """Student dashboard view"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    events = Event.objects.filter(
        for_grades__isnull=True
    ) | Event.objects.filter(
        for_grades__name=student_profile.grade if student_profile else ''
    )
    events = events.order_by('start_date')[:5]
    
    import datetime
    today = datetime.date.today()
    day_name = today.strftime('%A').lower()
    schedules = []
    if student_profile:
        schedules = ClassSchedule.objects.filter(
            class_section__grade__name=student_profile.grade,
            class_section__section=student_profile.section,
            day=day_name
        ).order_by('start_time')
    
    pending_assessments = []
    if student_profile:
        pending_assessments = StudentAssessment.objects.filter(
            student=student_profile,
            status='not_started'
        )[:5]
    
    recent_results = []
    if student_profile:
        recent_results = Result.objects.filter(
            student=student_profile
        ).order_by('-recorded_at')[:5]
    
    attendance_summary = None
    if student_profile:
        current_month = today.month
        current_year = today.year
        attendance_summary = AttendanceSummary.objects.filter(
            student=student_profile,
            month=current_month,
            year=current_year
        ).first()
    
    competitive_tests = []
    rank_data = {}
    subject_analytics = []
    if student_profile and student_profile.is_competitive:
        competitive_tests = StudentAssessment.objects.filter(
            student=student_profile,
            assessment__assessment_type__in=['quiz', 'test']
        ).order_by('-assessment__start_date')[:10]
        
        all_students_same_stream = StudentProfile.objects.filter(
            stream=student_profile.stream,
            coaching_type=student_profile.coaching_type
        )
        student_percentages = []
        for sp in all_students_same_stream:
            avg_result = Result.objects.filter(student=sp).aggregate(avg=models.Avg('percentage'))
            if avg_result['avg']:
                student_percentages.append((sp, float(avg_result['avg'])))
        
        student_percentages.sort(key=lambda x: x[1], reverse=True)
        for rank, (sp, pct) in enumerate(student_percentages, 1):
            if sp.id == student_profile.id:
                rank_data = {
                    'rank': rank,
                    'total': len(student_percentages),
                    'percentage': round(pct, 1)
                }
                break
        
        if student_profile:
            subject_results = Result.objects.filter(student=student_profile).values('subject__name').annotate(
                avg_percentage=models.Avg('percentage'),
                total_marks=models.Sum('marks_obtained')
            )
            for sr in subject_results:
                subject_analytics.append({
                    'subject': sr['subject__name'],
                    'average': round(float(sr['avg_percentage']), 1) if sr['avg_percentage'] else 0,
                    'total_marks': sr['total_marks']
                })
    
    context = {
        'student_profile': student_profile,
        'events': events,
        'schedules': schedules,
        'pending_assessments': pending_assessments,
        'recent_results': recent_results,
        'attendance_summary': attendance_summary,
        'competitive_tests': competitive_tests,
        'rank_data': rank_data,
        'subject_analytics': subject_analytics,
    }
    return render(request, 'student/dashboard.html', context)


@login_required
@student_required
def student_results(request):
    """Student results view"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    results = []
    if student_profile:
        results = Result.objects.filter(student=student_profile).order_by('-recorded_at')
    
    return render(request, 'student/results.html', {'results': results})


@login_required
@student_required
def student_attendance(request):
    """Student attendance view"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    attendances = []
    if student_profile:
        attendances = Attendance.objects.filter(student=student_profile).order_by('-date')[:30]
    
    summaries = []
    if student_profile:
        summaries = AttendanceSummary.objects.filter(student=student_profile).order_by('-year', '-month')
    
    return render(request, 'student/attendance.html', {'attendances': attendances, 'summaries': summaries})


@login_required
@student_required
def student_classes(request):
    """Student classes/schedule view"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    schedules = []
    if student_profile:
        schedules = ClassSchedule.objects.filter(
            class_section__grade__name=student_profile.grade,
            class_section__section=student_profile.section
        ).order_by('day', 'start_time')
    
    return render(request, 'student/classes.html', {'schedules': schedules})


@login_required
@student_required
def student_exams(request):
    """Student exams/assessments view"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    assessments_list = []
    if student_profile:
        student_assessments = StudentAssessment.objects.filter(
            student=student_profile
        ).order_by('-assessment__start_date')
        
        for sa in student_assessments:
            exam_info = {
                'id': sa.assessment.id,
                'subject': sa.assessment.subject,
                'exam_type': sa.assessment.get_assessment_type_display(),
                'date': sa.assessment.start_date.date(),
                'start_time': sa.assessment.start_date.time(),
                'duration': sa.assessment.duration_minutes,
                'total_marks': sa.assessment.total_marks,
                'passing_marks': sa.assessment.passing_marks,
                'status': sa.status,
                'marks_obtained': sa.marks_obtained,
                'is_past': sa.assessment.end_date < timezone.now(),
            }
            assessments_list.append(exam_info)
    
    return render(request, 'student/exams.html', {'exams': assessments_list})


@login_required
@student_required
def student_materials(request):
    """Student study materials view"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    materials = []
    if student_profile:
        materials = StudyMaterial.objects.filter(
            class_section__grade__name=student_profile.grade,
            class_section__section=student_profile.section,
            is_active=True
        ).order_by('-created_at')
    
    return render(request, 'student/materials.html', {'materials': materials})


@login_required
@student_required
def student_assessments(request):
    """Student assessments view"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    assessments_list = []
    if student_profile:
        assessments_list = StudentAssessment.objects.filter(
            student=student_profile
        ).order_by('-assessment__start_date')
    
    return render(request, 'student/assessments.html', {'assessments': assessments_list})


@login_required
@student_required
def student_events(request):
    """Student events view"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    events = Event.objects.all().order_by('-start_date')
    
    return render(request, 'student/events.html', {'events': events})


@login_required
@student_required
def student_chat(request):
    """Student chat view"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    chat_rooms = []
    messages_list = []
    if student_profile:
        chat_rooms = ChatRoom.objects.filter(student=student_profile, is_active=True)
        
        room_id = request.GET.get('room_id')
        if room_id:
            chat_room = ChatRoom.objects.filter(id=room_id, student=student_profile).first()
            if chat_room:
                messages_list = Message.objects.filter(chat_room=chat_room).order_by('created_at')
    
    return render(request, 'student/chat.html', {'chat_rooms': chat_rooms, 'messages': messages_list})


@login_required
@student_required
def take_quiz(request, assessment_id):
    """Student takes a quiz with timer"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        messages.error(request, 'Student profile not found.')
        return redirect('student_assessments')
    
    assessment = get_object_or_404(Assessment, id=assessment_id)
    
    student_assessment, created = StudentAssessment.objects.get_or_create(
        student=student_profile,
        assessment=assessment,
        defaults={'status': 'not_started'}
    )
    
    now = timezone.now()
    if now < assessment.start_date:
        messages.error(request, 'This quiz has not started yet.')
        return redirect('student_assessments')
    
    if now > assessment.end_date:
        messages.error(request, 'This quiz has ended.')
        return redirect('student_assessments')
    
    questions = AssessmentQuestion.objects.filter(assessment=assessment).order_by('order')
    
    if request.method == 'POST':
        answers = {}
        for question in questions:
            answer = request.POST.get(f'question_{question.id}')
            if answer:
                answers[str(question.id)] = answer
        
        student_assessment.answers = answers
        student_assessment.status = 'submitted'
        student_assessment.submitted_at = timezone.now()
        student_assessment.save()
        
        marks_obtained = 0
        for question in questions:
            if question.question_type == 'mcq' and str(question.id) in answers:
                if answers[str(question.id)].lower() == question.correct_answer.lower():
                    marks_obtained += question.marks
        
        student_assessment.marks_obtained = marks_obtained
        student_assessment.status = 'graded'
        student_assessment.graded_at = timezone.now()
        student_assessment.save()
        
        messages.success(request, 'Quiz submitted successfully!')
        return redirect('student_results')
    
    if student_assessment.status == 'not_started':
        student_assessment.status = 'in_progress'
        student_assessment.started_at = timezone.now()
        student_assessment.save()
    
    context = {
        'assessment': assessment,
        'student_assessment': student_assessment,
        'questions': questions,
        'time_limit': assessment.duration_minutes,
    }
    return render(request, 'student/take_quiz.html', context)


@login_required
@student_required
def submit_assignment(request, assessment_id):
    """Student submits an assignment"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        messages.error(request, 'Student profile not found.')
        return redirect('student_assessments')
    
    assessment = get_object_or_404(Assessment, id=assessment_id)
    
    student_assessment, created = StudentAssessment.objects.get_or_create(
        student=student_profile,
        assessment=assessment,
        defaults={'status': 'not_started'}
    )
    
    now = timezone.now()
    if now > assessment.end_date:
        messages.error(request, 'The deadline for this assignment has passed.')
        return redirect('student_assessments')
    
    if request.method == 'POST':
        assignment_text = request.POST.get('assignment_text', '')
        
        student_assessment.answers = {'assignment_text': assignment_text}
        student_assessment.status = 'submitted'
        student_assessment.submitted_at = timezone.now()
        student_assessment.save()
        
        messages.success(request, 'Assignment submitted successfully!')
        return redirect('student_assessments')
    
    context = {
        'assessment': assessment,
        'student_assessment': student_assessment,
    }
    return render(request, 'student/submit_assignment.html', context)
