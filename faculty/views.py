from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse
from accounts.models import FacultyProfile, StudentProfile
from accounts.decorators import faculty_required
from academics.models import Event, ClassSection, Subject, Grade
from assessments.models import Assessment, AssessmentQuestion, Result
from attendance.models import Attendance, ClassAttendance, ClassAttendanceRecord
from materials.models import StudyMaterial
from chat.models import ChatRoom, Message


@login_required
@faculty_required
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
@faculty_required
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
@faculty_required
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
@faculty_required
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
@faculty_required
def faculty_take_attendance(request):
    """Faculty take daily attendance - once in the morning"""
    import datetime
    from django.utils import timezone
    from attendance.models import Attendance, WorkingDay
    
    assigned_classes = request.user.assigned_classes
    assigned_subjects = request.user.assigned_subjects
    
    # Get current date
    today = datetime.date.today()
    
    # Get filter parameters from GET or POST
    selected_branch = request.POST.get('branch') or request.GET.get('branch', '')
    selected_year = request.POST.get('year') or request.GET.get('year', '')
    selected_section = request.POST.get('section') or request.GET.get('section', '')
    selected_date = request.POST.get('date') or request.GET.get('date', today.strftime('%Y-%m-%d'))
    
    # Get unique branches, years, and sections
    branches_set = set()
    years_set = set()
    sections_set = set()
    
    # From assigned classes
    for cls in assigned_classes:
        if cls.grade and cls.grade.name:
            years_set.add(str(cls.grade.name))
        if cls.section:
            sections_set.add(str(cls.section))
    
    # From students - get string values
    student_query = StudentProfile.objects.values_list('grade', 'section', 'stream').distinct()
    for grade, section, stream in student_query:
        if grade:
            years_set.add(str(grade))
        if section:
            sections_set.add(str(section))
        if stream:
            # stream could be a Stream object or string
            branches_set.add(str(stream))
    
    # From streams - get string values
    from accounts.models import Stream
    branches_set.update([str(s) for s in Stream.objects.values_list('name', flat=True)])
    
    # From assigned subjects
    if assigned_subjects:
        for subj in assigned_subjects:
            if subj.stream:
                branches_set.add(str(subj.stream))
    
    # Remove empty values
    branches_set.discard('')
    branches_set.discard('None')
    years_set.discard('')
    years_set.discard('None')
    sections_set.discard('')
    sections_set.discard('None')
    
    # Convert all to strings and sort
    branches = sorted([str(b) for b in branches_set])
    years = sorted([str(y) for y in years_set])
    sections = sorted([str(s) for s in sections_set])
    
    
    # Get students based on filters
    students = []
    if selected_branch or selected_year or selected_section:
        query = StudentProfile.objects.all()
        if selected_branch:
            # stream is a ForeignKey, so filter by stream__name
            query = query.filter(stream__name=selected_branch)
        if selected_year:
            query = query.filter(grade=selected_year)
        if selected_section:
            query = query.filter(section=selected_section)
        students = query.select_related('user')
    
    # Get existing attendance for selected date
    attendance_records = {}
    if selected_date and students:
        try:
            date = datetime.datetime.strptime(selected_date, '%Y-%m-%d').date()
        except:
            date = today
        existing_attendance = Attendance.objects.filter(
            student__in=students,
            date=date
        )
        for att in existing_attendance:
            attendance_records[att.student.id] = att
    
    if request.method == 'POST':
        selected_date = request.POST.get('date', today.strftime('%Y-%m-%d'))
        selected_branch = request.POST.get('branch', '')
        selected_year = request.POST.get('year', '')
        selected_section = request.POST.get('section', '')
        
        # Get list of present students from checkbox
        present_students = request.POST.getlist('attendance')
        
        if selected_year and selected_section:
            try:
                date = datetime.datetime.strptime(selected_date, '%Y-%m-%d').date()
            except:
                date = today
            
            # Get all students for the selected criteria
            query = StudentProfile.objects.all()
            if selected_branch:
                # stream is a ForeignKey, so filter by stream__name
                query = query.filter(stream__name=selected_branch)
            if selected_year:
                query = query.filter(grade=selected_year)
            if selected_section:
                query = query.filter(section=selected_section)
            
            students_to_mark = list(query)  # Convert to list to iterate
            
            present_count = 0
            absent_count = 0
            
            for student in students_to_mark:
                # Check if student is present (checkbox checked = present)
                is_present = str(student.id) in present_students
                
                status = 'present' if is_present else 'absent'
                
                if is_present:
                    present_count += 1
                else:
                    absent_count += 1
                
                # Create or update attendance
                attendance, created = Attendance.objects.update_or_create(
                    student=student,
                    date=date,
                    defaults={
                        'status': status,
                        'marked_by': request.user,
                        'marked_at': timezone.now()
                    }
                )
            
            # Show detailed message
            if absent_count == 0:
                messages.success(request, f'✅ All {present_count} students marked present!')
            elif present_count == 0:
                messages.error(request, f'⚠️ All {absent_count} students marked absent!')
            else:
                messages.success(request, f'✅ Attendance saved! Present: {present_count} | Absent: {absent_count}')
            
            # Redirect with filters
            return redirect(f'{reverse("faculty_attendance")}?branch={selected_branch}&year={selected_year}&section={selected_section}&date={selected_date}')
        else:
            messages.error(request, 'Please select Year and Section.')
    
    context = {
        'class_sections': assigned_classes,
        'branches': branches,
        'years': years,
        'sections': sections,
        'selected_branch': selected_branch,
        'selected_year': selected_year,
        'selected_section': selected_section,
        'selected_date': selected_date,
        'students': students,
        'attendance_records': attendance_records,
        'today': today,
    }
    return render(request, 'faculty/take_attendance.html', context)


@login_required
@faculty_required
def faculty_assessments(request):
    """Faculty assessments view - only for assigned subjects"""
    assigned_subjects = request.user.assigned_subjects
    
    assessments = []
    if assigned_subjects:
        assessments = Assessment.objects.filter(
            created_by=request.user,
            subject__in=assigned_subjects
        ).order_by('-created_at')
    
    return render(request, 'faculty/assessments.html', {
        'assessments': assessments,
        'subjects': assigned_subjects,
        'class_sections': request.user.assigned_classes
    })


@login_required
@faculty_required
def faculty_create_assessment(request):
    """Faculty create new assessment/quiz/assignment"""
    from django.utils import timezone
    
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
        # Handle both formats: '2024-01-15 14:30' and '2024-01-15T14:30'
        try:
            # Try with space first
            start = datetime.strptime(start_date.replace('T', ' '), '%Y-%m-%d %H:%M')
            end = datetime.strptime(end_date.replace('T', ' '), '%Y-%m-%d %H:%M')
        except ValueError:
            messages.error(request, 'Invalid date format. Please use the format: YYYY-MM-DD HH:MM')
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
            created_by=request.user
        )
        
        messages.success(request, f'Assessment "{title}" created successfully!')
        return redirect('faculty_assessments')
    
    return render(request, 'faculty/create_assessment.html', {
        'class_sections': assigned_classes,
        'subjects': assigned_subjects,
    })


@login_required
@faculty_required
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
@faculty_required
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
@faculty_required
def faculty_classes(request):
    """Faculty classes view - only assigned classes"""
    assigned_classes = request.user.assigned_classes
    
    return render(request, 'faculty/classes.html', {'class_sections': assigned_classes})


@login_required
@faculty_required
def faculty_materials(request):
    """Faculty study materials view - only own materials"""
    materials = StudyMaterial.objects.filter(
        uploaded_by=request.user
    ).order_by('-created_at')
    
    return render(request, 'faculty/materials.html', {'materials': materials})


@login_required
@faculty_required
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
@faculty_required
def faculty_events(request):
    """Faculty events view"""
    import datetime
    today = datetime.date.today()
    events = Event.objects.all().order_by('-start_date')
    return render(request, 'faculty/events.html', {'events': events, 'today': today})


@login_required
@faculty_required
def edit_assessment(request, assessment_id):
    """Edit an existing assessment"""
    from django.utils import timezone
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
            start = datetime.strptime(start_date.replace('T', ' '), '%Y-%m-%d %H:%M')
            end = datetime.strptime(end_date.replace('T', ' '), '%Y-%m-%d %H:%M')
        except ValueError:
            messages.error(request, 'Invalid date format. Please use the format: YYYY-MM-DD HH:MM')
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
@faculty_required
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
@faculty_required
def assessment_students(request, assessment_id):
    """View students who have taken or need to take the assessment"""
    from assessments.models import StudentAssessment
    
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    
    # Get all student assessments for this assessment
    student_assessments = StudentAssessment.objects.filter(
        assessment=assessment
    ).select_related('student__user')
    
    # Get students in the class section who haven't taken the assessment yet
    class_section = assessment.class_section
    all_students = StudentProfile.objects.filter(
        grade=class_section.grade.name,
        section=class_section.section
    )
    
    # Create a mapping of existing submissions
    submitted_students = {sa.student.id: sa for sa in student_assessments}
    
    # Build student list with their status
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
@faculty_required
def grade_student(request, assessment_id, student_id):
    """Grade a student's assessment submission"""
    from assessments.models import StudentAssessment
    
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    student = get_object_or_404(StudentProfile, id=student_id)
    
    # Get or create student assessment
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
        
        # Also create a Result record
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
        
        messages.success(request, f'Student graded successfully!')
        return redirect('assessment_students', assessment_id=assessment_id)
    
    return render(request, 'faculty/grade_student.html', {
        'assessment': assessment,
        'student': student,
        'student_assessment': student_assessment,
    })


@login_required
@faculty_required
def manage_questions(request, assessment_id):
    """Manage questions for an assessment"""
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    questions = AssessmentQuestion.objects.filter(assessment=assessment).order_by('order')
    
    return render(request, 'faculty/manage_questions.html', {
        'assessment': assessment,
        'questions': questions,
    })


@login_required
@faculty_required
def add_question(request, assessment_id):
    """Add a question to an assessment"""
    assessment = get_object_or_404(Assessment, id=assessment_id, created_by=request.user)
    
    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        question_type = request.POST.get('question_type')
        marks = request.POST.get('marks')
        correct_answer = request.POST.get('correct_answer')
        
        # For MCQ, get options
        options = {}
        if question_type == 'mcq':
            option_a = request.POST.get('option_a')
            option_b = request.POST.get('option_b')
            option_c = request.POST.get('option_c')
            option_d = request.POST.get('option_d')
            if option_a:
                options['A'] = option_a
            if option_b:
                options['B'] = option_b
            if option_c:
                options['C'] = option_c
            if option_d:
                options['D'] = option_d
        
        # Get the next order number
        last_question = AssessmentQuestion.objects.filter(assessment=assessment).order_by('-order').first()
        next_order = (last_question.order + 1) if last_question else 1
        
        question = AssessmentQuestion.objects.create(
            assessment=assessment,
            question_text=question_text,
            question_type=question_type,
            marks=int(marks),
            options=options if options else None,
            correct_answer=correct_answer,
            order=next_order
        )
        
        messages.success(request, 'Question added successfully!')
        return redirect('manage_questions', assessment_id=assessment_id)
    
    return render(request, 'faculty/add_question.html', {
        'assessment': assessment,
    })


@login_required
@faculty_required
def edit_question(request, question_id):
    """Edit a question"""
    question = get_object_or_404(AssessmentQuestion, id=question_id, assessment__created_by=request.user)
    assessment = question.assessment
    
    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        question_type = request.POST.get('question_type')
        marks = request.POST.get('marks')
        correct_answer = request.POST.get('correct_answer')
        
        # For MCQ, get options
        options = {}
        if question_type == 'mcq':
            option_a = request.POST.get('option_a')
            option_b = request.POST.get('option_b')
            option_c = request.POST.get('option_c')
            option_d = request.POST.get('option_d')
            if option_a:
                options['A'] = option_a
            if option_b:
                options['B'] = option_b
            if option_c:
                options['C'] = option_c
            if option_d:
                options['D'] = option_d
        
        question.question_text = question_text
        question.question_type = question_type
        question.marks = int(marks)
        question.options = options if options else None
        question.correct_answer = correct_answer
        question.save()
        
        messages.success(request, 'Question updated successfully!')
        return redirect('manage_questions', assessment_id=assessment.id)
    
    return render(request, 'faculty/edit_question.html', {
        'question': question,
        'assessment': assessment,
    })


@login_required
@faculty_required
def delete_question(request, question_id):
    """Delete a question"""
    question = get_object_or_404(AssessmentQuestion, id=question_id, assessment__created_by=request.user)
    assessment_id = question.assessment.id
    
    if request.method == 'POST':
        question.delete()
        messages.success(request, 'Question deleted successfully!')
        return redirect('manage_questions', assessment_id=assessment_id)
    
    return render(request, 'faculty/delete_question.html', {
        'question': question,
        'assessment_id': assessment_id,
    })
