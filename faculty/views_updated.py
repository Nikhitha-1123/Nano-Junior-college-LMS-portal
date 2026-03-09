from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse
from accounts.models import FacultyProfile, StudentProfile
from academics.models import Event, ClassSection, Subject, Grade
from assessments.models import Assessment, AssessmentQuestion, Result
from attendance.models import Attendance, ClassAttendance, ClassAttendanceRecord
from materials.models import StudyMaterial
from chat.models import ChatRoom, Message
from accounts.decorators import faculty_required


@login_required
def faculty_dashboard(request):
    """Faculty dashboard view"""
    try:
        faculty_profile = request.user.faculty_profile
    except FacultyProfile.DoesNotExist:
        faculty_profile = None
    
    assigned_subjects = request.user.assigned_subjects
    assigned_classes = request.user.assigned_classes
    
    events = Event.objects.all().order_by('start_date')[:5]
    
    assessments = []
    if assigned_subjects:
        assessments = Assessment.objects.filter(
            created_by=request.user,
            subject__in=assigned_subjects
        ).order_by('-created_at')[:5]
    
    students_count = 0
    if assigned_classes:
        students_count = StudentProfile.objects.filter(
            grade__in=assigned_classes.values_list('grade__name', flat=True)
        ).count()
    
    context = {
        'faculty_profile': faculty_profile,
        'assigned_subjects': assigned_subjects,
        'assigned_classes': assigned_classes,
        'events': events,
        'assessments': assessments,
        'students_count': students_count,
    }
    return render(request, 'faculty/dashboard.html', context)


@login_required
def faculty_students(request):
    """Faculty view students - only from assigned classes"""
    assigned_classes = request.user.assigned_classes
    students = []
    
    if assigned_classes:
        students = StudentProfile.objects.filter(
            grade__in=assigned_classes.values_list('grade__name', flat=True),
            section__in=assigned_classes.values_list('section', flat=True)
        ).distinct()
    
    return render(request, 'faculty/students.html', {'students': students})


@login_required
def faculty_student_detail(request, student_id):
    """Faculty view student details"""
    student = get_object_or_404(StudentProfile, id=student_id)
    results = Result.objects.filter(student=student).order_by('-recorded_at')
    attendances = Attendance.objects.filter(student=student).order_by('-date')[:30]
    
    return render(request, 'faculty/student_detail.html', {
        'student': student,
        'results': results,
        'attendances': attendances
    })


@login_required
def faculty_attendance(request):
    """Faculty attendance management view"""
    import datetime
    
    assigned_classes = request.user.assigned_classes
    assigned_subjects = request.user.assigned_subjects
    
    today = datetime.date.today()
    class_attendances = ClassAttendance.objects.filter(date=today).select_related('class_section', 'subject')
    
    context = {
        'class_sections': assigned_classes,
        'subjects': assigned_subjects,
        'class_attendances': class_attendances,
    }
    return render(request, 'faculty/attendance.html', context)


@login_required
def faculty_take_attendance(request):
    """Faculty take attendance for assigned classes"""
    import datetime
    
    assigned_classes = request.user.assigned_classes
    assigned_subjects = request.user.assigned_subjects
    
    if request.method == 'POST':
        class_section_id = request.POST.get('class_section')
        subject_id = request.POST.get('subject')
        date_str = request.POST.get('date')
        attendance_data = request.POST.getlist('attendance')
        
        from datetime import datetime
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except:
            date = datetime.today().date()
        
        class_section = get_object_or_404(ClassSection, id=class_section_id)
        subject = get_object_or_404(Subject, id=subject_id)
        
        class_attendance, created = ClassAttendance.objects.get_or_create(
            class_section=class_section,
            subject=subject,
            date=date,
            defaults={'faculty': request.user}
        )
        
        for student_id in attendance_data:
            student = get_object_or_404(StudentProfile, id=student_id)
            ClassAttendanceRecord.objects.get_or_create(
                class_attendance=class_attendance,
                student=student,
                defaults={'is_present': True}
            )
        
        messages.success(request, 'Attendance recorded successfully!')
        return redirect('faculty_attendance')
    
    return render(request, 'faculty/take_attendance.html', {
        'class_sections': assigned_classes,
        'subjects': assigned_subjects,
    })


@login_required
def faculty_assessments(request):
    """Faculty assessments view - only for assigned subjects"""
    from datetime import datetime
    
    assigned_subjects = request.user.assigned_subjects
    now = timezone.now()
    
    assessments = []
    if assigned_subjects:
        assessments_list = Assessment.objects.filter(
            created_by=request.user,
            subject__in=assigned_subjects
        ).order_by('-created_at')
        
        # Calculate status for each assessment
        for assessment in assessments_list:
            # Make timezone aware if needed
            start = assessment.start_date
            end = assessment.end_date
            if timezone.is_naive(start):
                start = timezone.make_aware(start)
            if timezone.is_naive(end):
                end = timezone.make_aware(end)
            
            if not assessment.is_active:
                assessment.display_status = 'inactive'
            elif now < start:
                assessment.display_status = 'upcoming'
            elif now > end:
                assessment.display_status = 'completed'
            else:
                assessment.display_status = 'active'
            
            assessments.append(assessment)
    
    return render(request, 'faculty/assessments.html', {
        'assessments': assessments,
        'subjects': assigned_subjects,
        'class_sections': request.user.assigned_classes,
        'now': now
    })


@login_required
def faculty_create_assessment(request):
    """Faculty create new assessment/quiz/assignment"""
    assigned_classes = request.user.assigned_classes
    assigned_subjects = request.user.assigned_subjects
    
    if request.method == 'POST':
        title = request.POST.get('title')
        assessment_type = request.POST.get('assessment_type')
        subject_id = request.POST.get('subject')
        class_section_id = request.POST.get('class_section')
        total_marks = request.POST.get('total_marks')
        passing_marks = request.POST.get('passing_marks')
        weightage = request.POST.get('weightage')
        duration_minutes = request.POST.get('duration_minutes')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        description = request.POST.get('description')
        instructions = request.POST.get('instructions')
        
        from datetime import datetime
        try:
            start = datetime.strptime(start_date, '%Y-%m-%dT%H:%M')
            end = datetime.strptime(end_date, '%Y-%m-%dT%H:%M')
        except:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d %H:%M')
                end = datetime.strptime(end_date, '%Y-%m-%d %H:%M')
            except:
                messages.error(request, 'Invalid date format')
                return redirect('faculty_create_assessment')
        
        subject = get_object_or_404(Subject, id=subject_id)
        class_section = get_object_or_404(ClassSection, id=class_section_id)
        
        assessment = Assessment.objects.create(
            title=title,
            assessment_type=assessment_type,
            subject=subject,
            class_section=class_section,
            total_marks=int(total_marks),
            passing_marks=int(passing_marks),
            weightage=float(weightage or 0),
            duration_minutes=int(duration_minutes or 60),
            start_date=timezone.make_aware(start),
            end_date=timezone.make_aware(end),
            description=description,
            instructions=instructions,
            created_by=request.user,
            is_active=True
        )
        
        messages.success(request, f'Assessment "{title}" created successfully!')
        return redirect('faculty_assessments')
    
    return render(request, 'faculty/create_assessment.html', {
        'class_sections': assigned_classes,
        'subjects': assigned_subjects,
    })


@login_required
def edit_assessment(request, assessment_id):
    """Edit an existing assessment"""
    from datetime import datetime
    
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    assigned_classes = request.user.assigned_classes
    assigned_subjects = request.user.assigned_subjects
    
    if request.method == 'POST':
        title = request.POST.get('title')
        assessment_type = request.POST.get('assessment_type')
        subject_id = request.POST.get('subject')
        class_section_id = request.POST.get('class_section')
        total_marks = request.POST.get('total_marks')
        passing_marks = request.POST.get('passing_marks')
        weightage = request.POST.get('weightage')
        duration_minutes = request.POST.get('duration_minutes')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        description = request.POST.get('description')
        instructions = request.POST.get('instructions')
        is_active = request.POST.get('is_active') == 'on'
        
        try:
            start = datetime.strptime(start_date, '%Y-%m-%dT%H:%M')
            end = datetime.strptime(end_date, '%Y-%m-%dT%H:%M')
        except:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d %H:%M')
                end = datetime.strptime(end_date, '%Y-%m-%d %H:%M')
            except:
                messages.error(request, 'Invalid date format')
                return redirect('edit_assessment', assessment_id=assessment_id)
        
        subject = get_object_or_404(Subject, id=subject_id)
        class_section = get_object_or_404(ClassSection, id=class_section_id)
        
        assessment.title = title
        assessment.assessment_type = assessment_type
        assessment.subject = subject
        assessment.class_section = class_section
        assessment.total_marks = int(total_marks)
        assessment.passing_marks = int(passing_marks)
        assessment.weightage = float(weightage or 0)
        assessment.duration_minutes = int(duration_minutes or 60)
        assessment.start_date = timezone.make_aware(start)
        assessment.end_date = timezone.make_aware(end)
        assessment.description = description
        assessment.instructions = instructions
        assessment.is_active = is_active
        assessment.save()
        
        messages.success(request, f'Assessment "{title}" updated successfully!')
        return redirect('faculty_assessments')
    
    return render(request, 'faculty/edit_assessment.html', {
        'assessment': assessment,
        'class_sections': assigned_classes,
        'subjects': assigned_subjects,
    })


@login_required
def delete_assessment(request, assessment_id):
    """Delete an assessment"""
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    
    if request.method == 'POST':
        title = assessment.title
        assessment.delete()
        messages.success(request, f'Assessment "{title}" deleted successfully!')
        return redirect('faculty_assessments')
    
    return render(request, 'faculty/delete_assessment.html', {'assessment': assessment})


@login_required
def assessment_students(request, assessment_id):
    """View students who have taken or need to take the assessment"""
    from assessments.models import StudentAssessment
    
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    
    student_assessments = StudentAssessment.objects.filter(
        assessment=assessment
    ).select_related('student__user')
    
    class_section = assessment.class_section
    
    # Get all students in this class section
    if class_section:
        all_students = StudentProfile.objects.filter(
            grade=class_section.grade.name,
            section=class_section.section
        )
    else:
        all_students = []
    
    submitted_students = {sa.student.id: sa for sa in student_assessments}
    
    students_data = []
    for student in all_students:
        if student.id in submitted_students:
            sa = submitted_students[student.id]
            students_data.append({
                'student': student,
                'status': sa.status,
                'marks_obtained': sa.marks_obtained,
                'student_assessment': sa
            })
        else:
            students_data.append({
                'student': student,
                'status': 'not_started',
                'marks_obtained': None,
                'student_assessment': None
            })
    
    return render(request, 'faculty/assessment_students.html', {
        'assessment': assessment,
        'students_data': students_data,
    })


@login_required
def grade_student(request, assessment_id, student_id):
    """Grade a student's assessment submission"""
    from assessments.models import StudentAssessment
    
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    student = get_object_or_404(StudentProfile, id=student_id)
    
    student_assessment, created = StudentAssessment.objects.get_or_create(
        student=student,
        assessment=assessment,
        defaults={'status': 'submitted'}
    )
    
    if request.method == 'POST':
        marks_obtained = request.POST.get('marks_obtained')
        feedback = request.POST.get('feedback')
        
        student_assessment.marks_obtained = marks_obtained
        student_assessment.status = 'graded'
        student_assessment.graded_by = request.user
        student_assessment.graded_at = timezone.now()
        student_assessment.feedback = feedback
        student_assessment.save()
        
        percentage = (float(marks_obtained) / float(assessment.total_marks)) * 100 if assessment.total_marks else 0
        
        if percentage >= 90:
            grade = 'A+'
        elif percentage >= 80:
            grade = 'A'
        elif percentage >= 70:
            grade = 'B+'
        elif percentage >= 60:
            grade = 'B'
        elif percentage >= 50:
            grade = 'C'
        else:
            grade = 'F'
        
        Result.objects.update_or_create(
            student=student,
            subject=assessment.subject,
            assessment=assessment,
            defaults={
                'marks_obtained': marks_obtained,
                'total_marks': assessment.total_marks,
                'grade': grade,
                'percentage': percentage,
                'remarks': feedback,
                'recorded_by': request.user
            }
        )
        
        messages.success(request, 'Student graded successfully!')
        return redirect('assessment_students', assessment_id=assessment_id)
    
    return render(request, 'faculty/grade_student.html', {
        'assessment': assessment,
        'student': student,
        'student_assessment': student_assessment,
    })


@login_required
def manage_questions(request, assessment_id):
    """Manage questions for an assessment"""
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    questions = AssessmentQuestion.objects.filter(assessment=assessment).order_by('order')
    
    return render(request, 'faculty/manage_questions.html', {
        'assessment': assessment,
        'questions': questions,
    })


@login_required
def add_question(request, assessment_id):
    """Add a question to an assessment"""
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    
    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        question_type = request.POST.get('question_type')
        marks = request.POST.get('marks')
        options = request.POST.get('options')
        correct_answer = request.POST.get('correct_answer')
        order = request.POST.get('order') or 0
        
        # Parse options if provided (JSON format)
        import json
        parsed_options = None
        if options:
            try:
                parsed_options = json.loads(options)
            except:
                parsed_options = options
        
        AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text=question_text,
            question_type=question_type,
            marks=int(marks),
            options=parsed_options,
            correct_answer=correct_answer,
            order=int(order)
        )
        
        messages.success(request, 'Question added successfully!')
        return redirect('manage_questions', assessment_id=assessment_id)
    
    return render(request, 'faculty/add_question.html', {'assessment': assessment})


@login_required
def edit_question(request, question_id):
    """Edit a question"""
    import json
    
    question = get_object_or_404(AssessmentQuestion, id=question_id)
    assessment = question.assessment
    
    # Only allow the creator to edit
    if assessment.created_by != request.user:
        messages.error(request, 'You are not authorized to edit this question.')
        return redirect('faculty_assessments')
    
    if request.method == 'POST':
        question.question_text = request.POST.get('question_text')
        question.question_type = request.POST.get('question_type')
        question.marks = int(request.POST.get('marks'))
        question.correct_answer = request.POST.get('correct_answer')
        question.order = int(request.POST.get('order') or 0)
        
        options = request.POST.get('options')
        if options:
            try:
                question.options = json.loads(options)
            except:
                question.options = options
        
        question.save()
        
        messages.success(request, 'Question updated successfully!')
        return redirect('manage_questions', assessment_id=assessment.id)
    
    return render(request, 'faculty/edit_question.html', {'question': question})


@login_required
def delete_question(request, question_id):
    """Delete a question"""
    question = get_object_or_404(AssessmentQuestion, id=question_id)
    assessment = question.assessment
    
    if assessment.created_by != request.user:
        messages.error(request, 'You are not authorized to delete this question.')
        return redirect('faculty_assessments')
    
    if request.method == 'POST':
        question.delete()
        messages.success(request, 'Question deleted successfully!')
        return redirect('manage_questions', assessment_id=assessment.id)
    
    return render(request, 'faculty/delete_question.html', {'question': question})


@login_required
def faculty_results(request):
    """Faculty results management view"""
    assigned_subjects = request.user.assigned_subjects
    
    results = []
    if assigned_subjects:
        results = Result.objects.filter(
            recorded_by=request.user,
            subject__in=assigned_subjects
        ).order_by('-recorded_at')
    
    return render(request, 'faculty/results.html', {'results': results})


@login_required
def faculty_add_result(request):
    """Faculty add student result"""
    assigned_subjects = request.user.assigned_subjects
    assigned_classes = request.user.assigned_classes
    
    if request.method == 'POST':
        student_id = request.POST.get('student')
        subject_id = request.POST.get('subject')
        assessment_id = request.POST.get('assessment')
        marks_obtained = request.POST.get('marks_obtained')
        total_marks = request.POST.get('total_marks')
        remarks = request.POST.get('remarks')
        
        student = get_object_or_404(StudentProfile, id=student_id)
        subject = get_object_or_404(Subject, id=subject_id)
        
        assessment = None
        if assessment_id:
            assessment = get_object_or_404(Assessment, id=assessment_id)
        
        percentage = (float(marks_obtained) / float(total_marks)) * 100 if total_marks else 0
        
        if percentage >= 90:
            grade = 'A+'
        elif percentage >= 80:
            grade = 'A'
        elif percentage >= 70:
            grade = 'B+'
        elif percentage >= 60:
            grade = 'B'
        elif percentage >= 50:
            grade = 'C'
        else:
            grade = 'F'
        
        Result.objects.create(
            student=student,
            subject=subject,
            assessment=assessment,
            marks_obtained=marks_obtained,
            total_marks=total_marks,
            grade=grade,
            percentage=percentage,
            remarks=remarks,
            recorded_by=request.user
        )
        
        messages.success(request, 'Result added successfully!')
        return redirect('faculty_results')
    
    students = []
    if assigned_classes:
        students = StudentProfile.objects.filter(
            grade__in=assigned_classes.values_list('grade__name', flat=True)
        )
    
    return render(request, 'faculty/add_result.html', {
        'students': students,
        'subjects': assigned_subjects,
        'assessments': Assessment.objects.filter(subject__in=assigned_subjects, is_active=True) if assigned_subjects else [],
    })


@login_required
def faculty_classes(request):
    """Faculty classes view - only assigned classes"""
    assigned_classes = request.user.assigned_classes
    
    return render(request, 'faculty/classes.html', {'class_sections': assigned_classes})


@login_required
def faculty_materials(request):
    """Faculty study materials view - only own materials"""
    materials = StudyMaterial.objects.filter(
        uploaded_by=request.user
    ).order_by('-created_at')
    
    return render(request, 'faculty/materials.html', {'materials': materials})


@login_required
def faculty_upload_material(request):
    """Faculty upload study material"""
    assigned_classes = request.user.assigned_classes
    assigned_subjects = request.user.assigned_subjects
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        subject_id = request.POST.get('subject')
        class_section_id = request.POST.get('class_section')
        material_type = request.POST.get('material_type')
        file_url = request.POST.get('file_url')
        content = request.POST.get('content')
        
        subject = get_object_or_404(Subject, id=subject_id)
        class_section = get_object_or_404(ClassSection, id=class_section_id)
        
        StudyMaterial.objects.create(
            title=title,
            description=description,
            subject=subject,
            class_section=class_section,
            material_type=material_type,
            file_url=file_url,
            content=content,
            uploaded_by=request.user,
            is_active=True
        )
        
        messages.success(request, 'Study material uploaded successfully!')
        return redirect('faculty_materials')
    
    return render(request, 'faculty/upload_material.html', {
        'class_sections': assigned_classes,
        'subjects': assigned_subjects,
    })


@login_required
def faculty_events(request):
    """Faculty events view"""
    import datetime
    today = datetime.date.today()
    events = Event.objects.all().order_by('-start_date')
    return render(request, 'faculty/events.html', {'events': events, 'today': today})


@login_required
def faculty_chat(request):
    """Faculty chat view"""
    try:
        faculty_profile = request.user.faculty_profile
    except FacultyProfile.DoesNotExist:
        faculty_profile = None
    
    chat_rooms = []
    messages_list = []
    selected_room = None
    selected_room_name = None
    student_list = []
    
    if faculty_profile:
        chat_rooms = ChatRoom.objects.filter(mentor=request.user, is_active=True)
        
        room_id = request.GET.get('room')
        if room_id:
            chat_room = ChatRoom.objects.filter(id=room_id, mentor=request.user).first()
            if chat_room:
                selected_room = room_id
                selected_room_name = chat_room.name
                messages_list = Message.objects.filter(chat_room=chat_room).order_by('created_at')
        
        # Get student list for creating new chat
        assigned_classes = request.user.assigned_classes
        if assigned_classes:
            student_list = StudentProfile.objects.filter(
                grade__in=assigned_classes.values_list('grade__name', flat=True),
                section__in=assigned_classes.values_list('section', flat=True)
            ).select_related('user')
    
    return render(request, 'faculty/chat.html', {
        'chat_rooms': chat_rooms, 
        'messages': messages_list,
        'selected_room': selected_room,
        'selected_room_name': selected_room_name,
        'student_list': student_list
    })


@login_required
def faculty_create_chat(request):
    """Faculty creates a new chat room with a student"""
    if request.method == 'POST':
        try:
            faculty_profile = request.user.faculty_profile
        except FacultyProfile.DoesNotExist:
            messages.error(request, 'Faculty profile not found.')
            return redirect('faculty_chat')
        
        student_id = request.POST.get('student_id')
        subject = request.POST.get('subject', '')
        
        if not student_id:
            messages.error(request, 'Please select a student.')
            return redirect('faculty_chat')
        
        try:
            student = StudentProfile.objects.get(id=student_id)
        except StudentProfile.DoesNotExist:
            messages.error(request, 'Student not found.')
            return redirect('faculty_chat')
        
        # Check if chat room already exists
        existing_room = ChatRoom.objects.filter(student=student, mentor=request.user).first()
        if existing_room:
            return redirect(f'{reverse("faculty_chat")}?room={existing_room.id}')
        
        # Create new chat room
        chat_room = ChatRoom.objects.create(
            student=student,
            mentor=request.user,
            name=f"Chat with {student.user.get_full_name()}"
        )
        
        messages.success(request, f'Chat room created with {student.user.get_full_name()}')
        return redirect(f'{reverse("faculty_chat")}?room={chat_room.id}')
    
    return redirect('faculty_chat')


@login_required
def faculty_send_message(request):
    """Faculty sends a message in a chat room"""
    if request.method == 'POST':
        try:
            faculty_profile = request.user.faculty_profile
        except FacultyProfile.DoesNotExist:
            messages.error(request, 'Faculty profile not found.')
            return redirect('faculty_chat')
        
        room_id = request.POST.get('room_id')
        message_content = request.POST.get('message', '').strip()
        
        if not room_id or not message_content:
            messages.error(request, 'Invalid message.')
            return redirect('faculty_chat')
        
        chat_room = ChatRoom.objects.filter(id=room_id, mentor=request.user).first()
        if not chat_room:
            messages.error(request, 'Chat room not found.')
            return redirect('faculty_chat')
        
        # Create the message
        Message.objects.create(
            chat_room=chat_room,
            sender=request.user,
            message=message_content
        )
        
        # Update chat room timestamp
        chat_room.save()
    
    return redirect(f'{reverse("faculty_chat")}?room={room_id}')
