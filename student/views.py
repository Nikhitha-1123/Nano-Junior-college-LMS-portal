from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.utils import timezone
from django.contrib import messages
from django.db import models
from django.urls import reverse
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
    upcoming_assessments = []
    if student_profile:
        # Get assessments that the student has started but not completed
        pending_assessments = StudentAssessment.objects.filter(
            student=student_profile,
            status__in=['not_started', 'in_progress']
        )[:5]
        
        # Get upcoming/available assessments that haven't been started yet
        now = timezone.now()
        all_assessments = Assessment.objects.filter(
            class_section__grade__name=student_profile.grade,
            class_section__section=student_profile.section,
            is_active=True
        )
        
        existing_ids = set(StudentAssessment.objects.filter(
            student=student_profile
        ).values_list('assessment_id', flat=True))
        
        for assessment in all_assessments:
            if assessment.id not in existing_ids:
                assessment_start = assessment.start_date
                assessment_end = assessment.end_date
                if timezone.is_naive(assessment_start):
                    assessment_start = timezone.make_aware(assessment_start)
                if timezone.is_naive(assessment_end):
                    assessment_end = timezone.make_aware(assessment_end)
                
                if now <= assessment_end:
                    upcoming_assessments.append(assessment)
        
        upcoming_assessments = upcoming_assessments[:5]
    
    recent_results = []
    if student_profile:
        recent_results = Result.objects.filter(
            student=student_profile
        ).order_by('-recorded_at')[:5]
    
    attendance_summary = None
    attendance_percentage = 0
    if student_profile:
        current_month = today.month
        current_year = today.year
        attendance_summary = AttendanceSummary.objects.filter(
            student=student_profile,
            month=current_month,
            year=current_year
        ).first()
        
        # Calculate overall attendance percentage from all records
        total_attendance = Attendance.objects.filter(student=student_profile)
        total_days = total_attendance.count()
        if total_days > 0:
            present_days = total_attendance.filter(status='present').count()
            attendance_percentage = round((present_days / total_days) * 100, 1)
    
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
        'upcoming_assessments': upcoming_assessments,
        'recent_results': recent_results,
        'attendance_summary': attendance_summary,
        'attendance_percentage': attendance_percentage,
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
    """Student attendance view - Simple, clear, informative, not editable"""
    import datetime
    
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    # Initialize all variables
    summaries = []
    overall_percentage = 0
    total_days = 0
    present_days = 0
    absent_days = 0
    late_days = 0
    status = 'eligible'
    status_class = 'success'
    status_message = ''
    daily_attendance = []
    calendar_data = []
    
    if student_profile:
        # Get all attendance records
        all_attendance = Attendance.objects.filter(student=student_profile)
        total_days = all_attendance.count()
        present_days = all_attendance.filter(status='present').count()
        late_days = all_attendance.filter(status='late').count()
        absent_days = all_attendance.filter(status='absent').count()
        
        # Calculate overall percentage (present + late = present)
        if total_days > 0:
            overall_percentage = round(((present_days + late_days) / total_days) * 100, 1)
        
        # Determine eligibility status
        if overall_percentage >= 75:
            status = 'good'
            status_class = 'success'
            status_message = 'Great! Your attendance is good. Keep it up!'
        elif overall_percentage >= 65:
            status = 'warning'
            status_class = 'warning'
            status_message = 'Warning: Your attendance is below 75%. Please improve your attendance.'
        else:
            status = 'low'
            status_class = 'danger'
            status_message = 'Alert: Your attendance is low. Please improve your attendance.'
        
        # Get monthly summaries
        summaries = AttendanceSummary.objects.filter(student=student_profile).order_by('-year', '-month')[:12]
        
        # Get recent attendance for graph (last 30 days) - order first, then slice
        recent_attendances = Attendance.objects.filter(student=student_profile).order_by('-date')[:30]
        # Convert to list to avoid query issues
        recent_list = list(recent_attendances)
        
        for att in recent_list:
            daily_attendance.append({
                'date': att.date.strftime('%d %b'),
                'status': att.status,
                'present': 1 if att.status in ['present', 'late'] else 0
            })
        daily_attendance.reverse()
        
        # Get calendar data for visual calendar view - sort the list in memory
        for att in sorted(recent_list, key=lambda x: x.date):
            calendar_data.append({
                'date': att.date.day,
                'month': att.date.strftime('%b'),
                'status': att.status,
                'is_present': att.status in ['present', 'late']
            })
    
    return render(request, 'student/attendance.html', {
        'summaries': summaries,
        'overall_percentage': overall_percentage,
        'total_days': total_days,
        'present_days': present_days,
        'absent_days': absent_days,
        'late_days': late_days,
        'status': status,
        'status_class': status_class,
        'status_message': status_message,
        'daily_attendance': daily_attendance,
        'calendar_data': calendar_data
    })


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
        # Get all active assessments for student's class section
        all_assessments = Assessment.objects.filter(
            class_section__grade__name=student_profile.grade,
            class_section__section=student_profile.section,
            is_active=True
        ).order_by('-start_date')
        
        # Get existing student assessment records
        existing_records = StudentAssessment.objects.filter(student=student_profile)
        existing_map = {sa.assessment.id: sa for sa in existing_records}
        
        now = timezone.now()
        
        # Build assessments list with student status and time-based access
        for assessment in all_assessments:
            if assessment.id in existing_map:
                sa = existing_map[assessment.id]
            else:
                from types import SimpleNamespace
                sa = SimpleNamespace()
                sa.assessment = assessment
                sa.student = student_profile
                sa.status = 'not_started'
                sa.marks_obtained = None
                sa.id = None
            
            # Add time-based status with explicit timezone handling
            assessment_start = assessment.start_date
            assessment_end = assessment.end_date
            if timezone.is_naive(assessment_start):
                assessment_start = timezone.make_aware(assessment_start)
            if timezone.is_naive(assessment_end):
                assessment_end = timezone.make_aware(assessment_end)
            
            if now < assessment_start:
                sa.time_status = 'upcoming'
            elif now >= assessment_end:
                sa.time_status = 'expired'
            else:
                sa.time_status = 'active'
            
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
                'time_status': sa.time_status,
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
    """Student assessments view - shows all active assessments for student's class"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        student_profile = None
    
    assessments_list = []
    if student_profile:
        # Get all active assessments for student's class section
        all_assessments = Assessment.objects.filter(
            class_section__grade__name=student_profile.grade,
            class_section__section=student_profile.section,
            is_active=True
        ).order_by('-start_date')
        
        # Get existing student assessment records
        existing_records = StudentAssessment.objects.filter(
            student=student_profile
        )
        existing_map = {sa.assessment.id: sa for sa in existing_records}
        
        now = timezone.now()
        
        # Build assessments list with student status and time-based access
        for assessment in all_assessments:
            if assessment.id in existing_map:
                sa = existing_map[assessment.id]
            else:
                # Create a temporary object for display (not saved to DB)
                from types import SimpleNamespace
                sa = SimpleNamespace()
                sa.assessment = assessment
                sa.student = student_profile
                sa.status = 'not_started'
                sa.marks_obtained = None
                sa.id = None
            
            # Add time-based status with explicit timezone handling
            sa.is_available = False
            sa.time_status = ''
            
            # Make timezone-aware
            assessment_start = assessment.start_date
            assessment_end = assessment.end_date
            if timezone.is_naive(assessment_start):
                assessment_start = timezone.make_aware(assessment_start)
            if timezone.is_naive(assessment_end):
                assessment_end = timezone.make_aware(assessment_end)
            
            if now < assessment_start:
                sa.time_status = 'upcoming'
                sa.status_display = 'Upcoming'
            elif now >= assessment_end:
                sa.time_status = 'expired'
                sa.status_display = 'Expired'
            else:
                sa.is_available = True
                sa.time_status = 'active'
                if sa.status == 'not_started':
                    sa.status_display = 'Available'
                elif sa.status == 'in_progress':
                    sa.status_display = 'In Progress'
                elif sa.status == 'submitted':
                    sa.status_display = 'Submitted'
                elif sa.status == 'graded':
                    sa.status_display = 'Graded'
                else:
                    sa.status_display = sa.get_status_display() if hasattr(sa, 'get_status_display') else sa.status
            
            assessments_list.append(sa)
    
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
    selected_room = None
    selected_room_name = None
    faculty_list = []
    
    if student_profile:
        chat_rooms = ChatRoom.objects.filter(student=student_profile, is_active=True)
        
        room_id = request.GET.get('room')
        if room_id:
            chat_room = ChatRoom.objects.filter(id=room_id, student=student_profile).first()
            if chat_room:
                selected_room = room_id
                selected_room_name = chat_room.name
                messages_list = Message.objects.filter(chat_room=chat_room).order_by('created_at')
        
        # Get faculty list for creating new chat
        from accounts.models import User
        faculty_list = User.objects.filter(role='faculty', is_active=True)
    
    return render(request, 'student/chat.html', {
        'chat_rooms': chat_rooms, 
        'messages': messages_list,
        'selected_room': selected_room,
        'selected_room_name': selected_room_name,
        'faculty_list': faculty_list
    })


@login_required
@student_required
def student_create_chat(request):
    """Student creates a new chat room with a faculty member"""
    if request.method == 'POST':
        try:
            student_profile = request.user.student_profile
        except StudentProfile.DoesNotExist:
            messages.error(request, 'Student profile not found.')
            return redirect('student_chat')
        
        faculty_id = request.POST.get('faculty_id')
        subject = request.POST.get('subject', '')
        
        if not faculty_id:
            messages.error(request, 'Please select a faculty member.')
            return redirect('student_chat')
        
        from accounts.models import User
        from academics.models import Subject
        
        try:
            faculty = User.objects.get(id=faculty_id, role='faculty')
        except User.DoesNotExist:
            messages.error(request, 'Faculty member not found.')
            return redirect('student_chat')
        
        # Check if chat room already exists
        existing_room = ChatRoom.objects.filter(student=student_profile, mentor=faculty).first()
        if existing_room:
            return redirect(f'{reverse("student_chat")}?room={existing_room.id}')
        
        # Create new chat room
        chat_room = ChatRoom.objects.create(
            student=student_profile,
            mentor=faculty,
            name=f"Chat with {faculty.get_full_name()}"
        )
        
        messages.success(request, f'Chat room created with {faculty.get_full_name()}')
        return redirect(f'{reverse("student_chat")}?room={chat_room.id}')
    
    return redirect('student_chat')


@login_required
@student_required
def student_send_message(request):
    """Student sends a message in a chat room"""
    if request.method == 'POST':
        try:
            student_profile = request.user.student_profile
        except StudentProfile.DoesNotExist:
            messages.error(request, 'Student profile not found.')
            return redirect('student_chat')
        
        room_id = request.POST.get('room_id')
        message_content = request.POST.get('message', '').strip()
        
        if not room_id or not message_content:
            messages.error(request, 'Invalid message.')
            return redirect('student_chat')
        
        chat_room = ChatRoom.objects.filter(id=room_id, student=student_profile).first()
        if not chat_room:
            messages.error(request, 'Chat room not found.')
            return redirect('student_chat')
        
        # Create the message
        Message.objects.create(
            chat_room=chat_room,
            sender=request.user,
            message=message_content
        )
        
        # Update chat room timestamp
        chat_room.save()
    
    return redirect(f'{reverse("student_chat")}?room={room_id}')


@login_required
@student_required
def take_quiz(request, assessment_id):
    """Student takes a quiz with timer - only accessible during assessment time"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        messages.error(request, 'Student profile not found.')
        return redirect('student_assessments')
    
    assessment = get_object_or_404(Assessment, id=assessment_id)
    
    # SECURITY CHECK 1: Verify assessment is for student's class
    if (assessment.class_section.grade.name != student_profile.grade or 
        assessment.class_section.section != student_profile.section):
        messages.error(request, 'You are not authorized to take this quiz.')
        return redirect('student_assessments')
    
    # SECURITY CHECK 2: Verify assessment is active
    if not assessment.is_active:
        messages.error(request, 'This quiz is not currently active.')
        return redirect('student_assessments')
    
    # Check if assessment is within the allowed time window
    now = timezone.now()
    
    # Make timezone-aware
    assessment_start = assessment.start_date
    assessment_end = assessment.end_date
    if timezone.is_naive(assessment_start):
        assessment_start = timezone.make_aware(assessment_start)
    if timezone.is_naive(assessment_end):
        assessment_end = timezone.make_aware(assessment_end)
    
    if now < assessment_start:
        messages.error(request, 'This quiz has not started yet. Please come back at the scheduled time.')
        return redirect('student_assessments')
    
    if now >= assessment_end:
        messages.error(request, 'This quiz has ended. You can no longer attempt this quiz.')
        return redirect('student_assessments')
    
    student_assessment, created = StudentAssessment.objects.get_or_create(
        student=student_profile,
        assessment=assessment,
        defaults={'status': 'not_started'}
    )
    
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
        
        # Auto-grade if MCQ questions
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
    """Student submits an assignment - only accessible during assessment time"""
    try:
        student_profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        messages.error(request, 'Student profile not found.')
        return redirect('student_assessments')
    
    assessment = get_object_or_404(Assessment, id=assessment_id)
    
    # SECURITY CHECK 1: Verify assessment is for student's class
    if (assessment.class_section.grade.name != student_profile.grade or 
        assessment.class_section.section != student_profile.section):
        messages.error(request, 'You are not authorized to submit this assignment.')
        return redirect('student_assessments')
    
    # SECURITY CHECK 2: Verify assessment is active
    if not assessment.is_active:
        messages.error(request, 'This assignment is not currently active.')
        return redirect('student_assessments')
    
    # Check if assessment is within the allowed time window
    now = timezone.now()
    
    # Make timezone-aware
    assessment_start = assessment.start_date
    assessment_end = assessment.end_date
    if timezone.is_naive(assessment_start):
        assessment_start = timezone.make_aware(assessment_start)
    if timezone.is_naive(assessment_end):
        assessment_end = timezone.make_aware(assessment_end)
    
    if now < assessment_start:
        messages.error(request, 'This assignment has not started yet. Please come back at the scheduled time.')
        return redirect('student_assessments')
    
    if now >= assessment_end:
        messages.error(request, 'The deadline for this assignment has passed. You can no longer submit.')
        return redirect('student_assessments')
    
    student_assessment, created = StudentAssessment.objects.get_or_create(
        student=student_profile,
        assessment=assessment,
        defaults={'status': 'not_started'}
    )
    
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
