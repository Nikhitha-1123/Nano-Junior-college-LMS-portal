from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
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
    """Faculty take attendance for assigned classes"""
    import datetime
    
    assigned_classes = request.user.assigned_classes
    assigned_subjects = request.user.assigned_subjects
    
    if request.method == 'POST':
        class_section_id = request.POST.get('class_section')
        subject_id = request.POST.get('subject')
        date_str = request.POST.get('date')
        attendance_data = request.POST.getlist('attendance')
        
        # Validate that class_section_id and subject_id are numeric
        if class_section_id and class_section_id.isdigit():
            class_section_id = int(class_section_id)
        else:
            messages.error(request, 'Invalid class section selected. Please try again.')
            return render(request, 'faculty/take_attendance.html', {
                'class_sections': assigned_classes,
                'subjects': assigned_subjects,
            })
        
        if subject_id and subject_id.isdigit():
            subject_id = int(subject_id)
        else:
            messages.error(request, 'Invalid subject selected. Please try again.')
            return render(request, 'faculty/take_attendance.html', {
                'class_sections': assigned_classes,
                'subjects': assigned_subjects,
            })
        
        from datetime import datetime
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except:
            date = datetime.today().date()
        
        class_section = get_object_or_404(ClassSection, id=class_section_id)
        subject = get_object_or_404(Subject, id=subject_id)
        
        from datetime import time
        class_attendance, created = ClassAttendance.objects.get_or_create(
            class_section=class_section,
            subject=subject,
            date=date,
            defaults={
                'marked_by': request.user,
                'start_time': time(9, 0),  # Default start time
                'end_time': time(10, 0),   # Default end time
            }
        )
        
        for student_id in attendance_data:
            student = get_object_or_404(StudentProfile, id=student_id)
            ClassAttendanceRecord.objects.get_or_create(
                class_attendance=class_attendance,
                student=student,
                defaults={'status': 'present'}
            )
        
        messages.success(request, 'Attendance recorded successfully!')
        return redirect('faculty_attendance')
    
    return render(request, 'faculty/take_attendance.html', {
        'class_sections': assigned_classes,
        'subjects': assigned_subjects,
    })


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
    
    return render(request, 'faculty/assessments.html', {'assessments': assessments})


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
