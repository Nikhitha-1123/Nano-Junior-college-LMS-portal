from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.db import models
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
import csv
from datetime import datetime, timedelta
from accounts.models import StudentProfile, FacultyProfile, PrincipalProfile, User, Stream
from academics.models import Event, ClassSection, StudentFeePayment, Grade, Subject
from assessments.models import Assessment, Result
from attendance.models import Attendance, AttendanceSummary


@login_required
def principal_dashboard(request):
    """Principal dashboard view"""
    # Get principal profile
    try:
        principal_profile = request.user.principal_profile
    except PrincipalProfile.DoesNotExist:
        principal_profile = None
    
    # Get statistics
    total_students = StudentProfile.objects.count()
    total_faculty = FacultyProfile.objects.count()
    
    # Get recent events
    events = Event.objects.all().order_by('-start_date')[:5]
    
    # Get recent results
    recent_results = Result.objects.order_by('-recorded_at')[:10]
    
    # Get fee summary
    import datetime
    today = datetime.date.today()
    current_month = today.month
    current_year = today.year
    
    total_fees_collected = StudentFeePayment.objects.filter(
        payment_date__month=current_month,
        payment_date__year=current_year,
        status='paid'
    ).aggregate(total=models.Sum('amount_paid'))['total'] or 0
    
    context = {
        'principal_profile': principal_profile,
        'total_students': total_students,
        'total_faculty': total_faculty,
        'events': events,
        'recent_results': recent_results,
        'total_fees_collected': total_fees_collected,
    }
    return render(request, 'principal/dashboard.html', context)


@login_required
def principal_search_student(request):
    """Principal search student by ID"""
    student = None
    results = None
    attendance_records = None
    fee_payments = None
    
    student_id = request.GET.get('student_id')
    if student_id:
        student = StudentProfile.objects.filter(student_id=student_id).first()
        if student:
            # Get results
            results = Result.objects.filter(student=student).order_by('-recorded_at')
            # Get attendance
            attendance_records = Attendance.objects.filter(student=student).order_by('-date')[:30]
            # Get fee payments
            fee_payments = StudentFeePayment.objects.filter(student=student).order_by('-payment_date')
    
    return render(request, 'principal/student_search.html', {
        'student': student,
        'results': results,
        'attendance_records': attendance_records,
        'fee_payments': fee_payments,
    })


@login_required
def principal_student_detail(request, student_id):
    """Principal view student details"""
    student = get_object_or_404(StudentProfile, id=student_id)
    
    # Get all related data
    results = Result.objects.filter(student=student).order_by('-recorded_at')
    attendances = Attendance.objects.filter(student=student).order_by('-date')[:30]
    summaries = AttendanceSummary.objects.filter(student=student).order_by('-year', '-month')
    fee_payments = StudentFeePayment.objects.filter(student=student).order_by('-payment_date')
    
    return render(request, 'principal/student_detail.html', {
        'student': student,
        'results': results,
        'attendances': attendances,
        'summaries': summaries,
        'fee_payments': fee_payments,
    })


@login_required
def principal_all_students(request):
    """Principal view all students"""
    students = StudentProfile.objects.all().select_related('user')
    return render(request, 'principal/all_students.html', {'students': students})


@login_required
def principal_all_faculty(request):
    """Principal view all faculty"""
    faculty = FacultyProfile.objects.all().select_related('user')
    return render(request, 'principal/all_faculty.html', {'faculty': faculty})


@login_required
def principal_faculty_detail(request, faculty_id):
    """Principal view faculty details"""
    faculty = get_object_or_404(FacultyProfile, id=faculty_id)
    
    # Get faculty's assigned subjects
    assigned_subjects = faculty.user.subjects.all()
    
    # Get faculty's assessments
    assessments = Assessment.objects.filter(created_by=faculty.user).order_by('-created_at')
    
    # Get faculty's results entry
    results = Result.objects.filter(recorded_by=faculty.user).order_by('-recorded_at')[:20]
    
    return render(request, 'principal/faculty_detail.html', {
        'faculty': faculty,
        'assigned_subjects': assigned_subjects,
        'assessments': assessments,
        'results': results,
    })


@login_required
def principal_attendance(request):
    """Principal view attendance overview with analytics"""
    import datetime
    from django.db.models import Count, Avg
    
    # Get date filter
    date_str = request.GET.get('date')
    if date_str:
        selected_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
    else:
        selected_date = datetime.date.today()
    
    # Get attendance for selected date
    attendances = Attendance.objects.filter(date=selected_date).select_related('student__user')
    
    # Calculate attendance percentage
    total_students = StudentProfile.objects.count()
    present_count = attendances.filter(is_present=True).count()
    attendance_percentage = (present_count / total_students * 100) if total_students > 0 else 0
    
    # Get grade-wise attendance
    grade_attendance = []
    for grade_name in StudentProfile.objects.values_list('grade', flat=True).distinct():
        grade_students = StudentProfile.objects.filter(grade=grade_name)
        grade_total = grade_students.count()
        grade_present = attendances.filter(student__in=grade_students, is_present=True).count()
        grade_pct = (grade_present / grade_total * 100) if grade_total > 0 else 0
        grade_attendance.append({
            'grade': grade_name,
            'total': grade_total,
            'present': grade_present,
            'percentage': round(grade_pct, 1)
        })
    
    prev_date = selected_date - datetime.timedelta(days=1)
    next_date = selected_date + datetime.timedelta(days=1)
    
    context = {
        'selected_date': selected_date,
        'prev_date': prev_date,
        'next_date': next_date,
        'attendances': attendances,
        'total_students': total_students,
        'present_count': present_count,
        'attendance_percentage': round(attendance_percentage, 1),
        'grade_attendance': grade_attendance,
    }
    return render(request, 'principal/attendance.html', context)


@login_required
def principal_events(request):
    """Principal events view"""
    events = Event.objects.all().order_by('-start_date')
    class_sections = ClassSection.objects.all()
    return render(request, 'principal/events.html', {'events': events, 'class_sections': class_sections})


@login_required
def principal_create_event(request):
    """Principal create event"""
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        event_type = request.POST.get('event_type', 'other')
        start_date_str = request.POST.get('start_date')
        end_date_str = request.POST.get('end_date')
        for_grades_id = request.POST.get('for_grades')
        
        if not title or not start_date_str or not end_date_str:
            messages.error(request, 'Please provide event title, start date and end date.')
            events = Event.objects.all().order_by('-start_date')
            class_sections = ClassSection.objects.all()
            return render(request, 'principal/events.html', {'events': events, 'class_sections': class_sections})
        
        from datetime import datetime
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        except ValueError:
            messages.error(request, 'Invalid date format. Please use YYYY-MM-DD.')
            events = Event.objects.all().order_by('-start_date')
            class_sections = ClassSection.objects.all()
            return render(request, 'principal/events.html', {'events': events, 'class_sections': class_sections})
        
        # Create event
        event = Event.objects.create(
            title=title,
            description=description,
            event_type=event_type,
            start_date=start_date,
            end_date=end_date,
            created_by=request.user
        )
        
        # Handle for_grades (optional)
        if for_grades_id:
            try:
                grade = Grade.objects.get(id=for_grades_id)
                event.for_grades.add(grade)
            except Grade.DoesNotExist:
                pass
        
        messages.success(request, f'Event "{title}" created successfully!')
        return redirect('principal_events')
    
    # GET request - show the form
    events = Event.objects.all().order_by('-start_date')
    class_sections = ClassSection.objects.all()
    return render(request, 'principal/events.html', {'events': events, 'class_sections': class_sections})


@login_required
def principal_fees(request):
    """Principal fees view"""
    from django.db.models import Sum
    
    # Get fee payments
    fee_payments = StudentFeePayment.objects.all().select_related('student__user').order_by('-payment_date')
    
    # Calculate totals
    total_collected = fee_payments.filter(status='paid').aggregate(total=Sum('amount_paid'))['total'] or 0
    total_pending = fee_payments.filter(status='pending').aggregate(total=Sum('amount_paid'))['total'] or 0
    
    context = {
        'fee_payments': fee_payments,
        'total_collected': total_collected,
        'total_pending': total_pending,
    }
    return render(request, 'principal/fees.html', context)


# ==================== Reports & Analytics ====================

@login_required
def generate_reports(request):
    """Generate various reports"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    # Get available data for reports
    streams = Stream.objects.all()
    grades = Grade.objects.all()
    subjects = Subject.objects.all()
    
    report_type = request.GET.get('type', 'students')
    
    context = {
        'streams': streams,
        'grades': grades,
        'subjects': subjects,
        'report_type': report_type,
    }
    return render(request, 'principal/reports.html', context)


@login_required
def download_report(request):
    """Download report as CSV"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    report_type = request.GET.get('type', 'students')
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.csv"'
    
    writer = csv.writer(response)
    
    if report_type == 'students':
        writer.writerow(['Student ID', 'Name', 'Grade', 'Section', 'Stream', 'Email', 'Phone'])
        for student in StudentProfile.objects.select_related('user').all():
            writer.writerow([
                student.student_id or '',
                student.user.get_full_name(),
                student.grade,
                student.section,
                student.stream.code if student.stream else '',
                student.user.email,
                student.user.phone
            ])
    
    elif report_type == 'attendance':
        writer.writerow(['Date', 'Student', 'Grade', 'Status'])
        attendances = Attendance.objects.select_related('student__user').order_by('-date')[:1000]
        for att in attendances:
            writer.writerow([
                att.date,
                att.student.user.get_full_name(),
                att.student.grade,
                'Present' if att.is_present else 'Absent'
            ])
    
    elif report_type == 'results':
        writer.writerow(['Student', 'Subject', 'Assessment', 'Marks Obtained', 'Total Marks', 'Percentage', 'Grade', 'Date'])
        results = Result.objects.select_related('student__user', 'subject', 'assessment').order_by('-recorded_at')[:1000]
        for r in results:
            writer.writerow([
                r.student.user.get_full_name(),
                r.subject.name,
                r.assessment.title if r.assessment else 'N/A',
                r.marks_obtained,
                r.total_marks,
                r.percentage,
                r.grade,
                r.recorded_at.date()
            ])
    
    elif report_type == 'fees':
        writer.writerow(['Student', 'Grade', 'Amount Paid', 'Payment Date', 'Status', 'Transaction ID'])
        payments = StudentFeePayment.objects.select_related('student__user').order_by('-payment_date')[:1000]
        for p in payments:
            writer.writerow([
                p.student.user.get_full_name(),
                p.student.grade,
                p.amount_paid,
                p.payment_date,
                p.status,
                p.transaction_id
            ])
    
    return response


@login_required
def branch_performance(request):
    """View branch-wise (stream) performance"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    # Get stream filter
    stream_id = request.GET.get('stream')
    
    # Get performance by stream
    stream_performance = []
    for stream in Stream.objects.all():
        students = StudentProfile.objects.filter(stream=stream)
        student_count = students.count()
        
        if student_count > 0:
            # Get results for this stream
            results = Result.objects.filter(student__in=students)
            avg_percentage = results.aggregate(avg=models.Avg('percentage'))['avg'] or 0
            
            # Get grade-wise performance
            grade_performance = []
            for grade_name in students.values_list('grade', flat=True).distinct():
                grade_students = students.filter(grade=grade_name)
                grade_results = results.filter(student__in=grade_students)
                grade_avg = grade_results.aggregate(avg=models.Avg('percentage'))['avg'] or 0
                grade_performance.append({
                    'grade': grade_name,
                    'students': grade_students.count(),
                    'average': round(grade_avg, 1)
                })
            
            stream_performance.append({
                'stream': stream,
                'students': student_count,
                'average_percentage': round(avg_percentage, 1),
                'grade_performance': grade_performance
            })
    
    # Get top performers
    top_students = Result.objects.values(
        'student__user__first_name',
        'student__user__last_name',
        'student__student_id',
        'student__grade',
        'student__section'
    ).annotate(
        avg_percentage=models.Avg('percentage')
    ).order_by('-avg_percentage')[:10]
    
    context = {
        'stream_performance': stream_performance,
        'top_students': top_students,
    }
    return render(request, 'principal/branch_performance.html', context)


@login_required
def attendance_analytics(request):
    """View detailed attendance analytics"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    import datetime
    from django.db.models import Count, Avg
    
    # Get date range
    days = int(request.GET.get('days', 30))
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=days)
    
    # Daily attendance trend
    daily_attendance = []
    current_date = start_date
    while current_date <= end_date:
        total = Attendance.objects.filter(date=current_date).count()
        present = Attendance.objects.filter(date=current_date, is_present=True).count()
        pct = (present / total * 100) if total > 0 else 0
        daily_attendance.append({
            'date': current_date,
            'total': total,
            'present': present,
            'percentage': round(pct, 1)
        })
        current_date += datetime.timedelta(days=1)
    
    # Grade-wise attendance
    grade_attendance = []
    for grade_name in StudentProfile.objects.values_list('grade', flat=True).distinct():
        grade_students = StudentProfile.objects.filter(grade=grade_name)
        grade_total = grade_students.count() * days
        grade_present = Attendance.objects.filter(
            student__in=grade_students,
            is_present=True,
            date__range=[start_date, end_date]
        ).count()
        pct = (grade_present / grade_total * 100) if grade_total > 0 else 0
        grade_attendance.append({
            'grade': grade_name,
            'percentage': round(pct, 1)
        })
    
    # Stream-wise attendance
    stream_attendance = []
    for stream in Stream.objects.all():
        stream_students = StudentProfile.objects.filter(stream=stream)
        stream_total = stream_students.count() * days
        stream_present = Attendance.objects.filter(
            student__in=stream_students,
            is_present=True,
            date__range=[start_date, end_date]
        ).count()
        pct = (stream_present / stream_total * 100) if stream_total > 0 else 0
        stream_attendance.append({
            'stream': stream.name,
            'percentage': round(pct, 1)
        })
    
    context = {
        'days': days,
        'start_date': start_date,
        'end_date': end_date,
        'daily_attendance': daily_attendance,
        'grade_attendance': grade_attendance,
        'stream_attendance': stream_attendance,
    }
    return render(request, 'principal/attendance_analytics.html', context)


# ==================== Marks Locking ====================

@login_required
def lock_marks(request):
    """Lock/unlock marks for assessments"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    # Get all assessments
    assessments = Assessment.objects.all().order_by('-created_at')
    
    # Group results by assessment
    assessment_results = {}
    for assessment in assessments:
        results = Result.objects.filter(assessment=assessment)
        total_results = results.count()
        graded_count = results.exclude(marks_obtained__isnull=True).count()
        is_locked = getattr(assessment, 'is_locked', False)
        
        assessment_results[assessment.id] = {
            'assessment': assessment,
            'total_results': total_results,
            'graded_count': graded_count,
            'is_locked': is_locked
        }
    
    context = {
        'assessments': assessments,
        'assessment_results': assessment_results,
    }
    return render(request, 'principal/lock_marks.html', context)


@login_required
def toggle_marks_lock(request, assessment_id):
    """Toggle marks lock status for an assessment"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    assessment = get_object_or_404(Assessment, id=assessment_id)
    
    # Toggle lock status (add field if not exists)
    if hasattr(assessment, 'is_locked'):
        assessment.is_locked = not assessment.is_locked
        assessment.save()
        status = 'locked' if assessment.is_locked else 'unlocked'
        messages.success(request, f'Marks for "{assessment.title}" have been {status}.')
    else:
        # Create the field dynamically
        from django.db import connection
        try:
            # Add is_locked field if not exists
            with connection.schema_editor() as schema_editor:
                pass  # Field would need migration
        except:
            pass
        messages.info(request, 'Marks locking feature requires database update. Please run migrations.')
    
    return redirect('lock_marks')


# ==================== Admin Setup Views ====================

@login_required
def admin_setup(request):
    """Admin Setup Dashboard - Main entry point for initial configuration"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied. Only principals can access this page.')
        return redirect('principal_dashboard')
    
    # Get counts for dashboard
    streams_count = Stream.objects.count()
    grades_count = Grade.objects.count()
    sections_count = ClassSection.objects.count()
    subjects_count = Subject.objects.count()
    students_count = StudentProfile.objects.count()
    faculty_count = FacultyProfile.objects.count()
    
    context = {
        'streams_count': streams_count,
        'grades_count': grades_count,
        'sections_count': sections_count,
        'subjects_count': subjects_count,
        'students_count': students_count,
        'faculty_count': faculty_count,
    }
    return render(request, 'principal/setup.html', context)


@login_required
def manage_streams(request):
    """Manage Streams and Subjects"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    streams = Stream.objects.all().prefetch_related('subjects')
    
    if request.method == 'POST':
        # Create new stream
        if 'create_stream' in request.POST:
            name = request.POST.get('name')
            code = request.POST.get('code')
            description = request.POST.get('description', '')
            
            if name and code:
                if Stream.objects.filter(name=name).exists():
                    messages.warning(request, f'Stream {code} already exists!')
                else:
                    Stream.objects.create(name=name, code=code, description=description)
                    messages.success(request, f'Stream {code} created successfully!')
            else:
                messages.error(request, 'Please provide stream name and code.')
        
        # Create new subject
        elif 'create_subject' in request.POST:
            name = request.POST.get('name')
            code = request.POST.get('code')
            description = request.POST.get('description', '')
            stream_id = request.POST.get('stream')
            
            if name and code:
                if Subject.objects.filter(code=code).exists():
                    messages.warning(request, f'Subject with code {code} already exists!')
                else:
                    stream = Stream.objects.get(id=stream_id) if stream_id else None
                    Subject.objects.create(name=name, code=code, description=description, stream=stream)
                    messages.success(request, f'Subject {code} created successfully!')
            else:
                messages.error(request, 'Please provide subject name and code.')
        
        return redirect('manage_streams')
    
    return render(request, 'principal/manage_streams.html', {'streams': streams})


@login_required
def delete_stream(request, stream_id):
    """Delete a stream"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    stream = get_object_or_404(Stream, id=stream_id)
    stream_name = stream.code
    stream.delete()
    messages.success(request, f'Stream {stream_name} deleted successfully!')
    return redirect('manage_streams')


@login_required
def delete_subject(request, subject_id):
    """Delete a subject"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    subject = get_object_or_404(Subject, id=subject_id)
    subject_name = subject.name
    subject.delete()
    messages.success(request, f'Subject {subject_name} deleted successfully!')
    return redirect('manage_streams')


@login_required
def manage_grades(request):
    """Manage Grades and Sections"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    grades = Grade.objects.all().prefetch_related('sections')
    academic_year = '2024-2025'
    
    if request.method == 'POST':
        if 'create_grade' in request.POST:
            name = request.POST.get('name')
            level = request.POST.get('level')
            description = request.POST.get('description', '')
            
            if name and level:
                try:
                    level = int(level)
                    if Grade.objects.filter(level=level).exists():
                        messages.warning(request, f'Grade with level {level} already exists!')
                    else:
                        Grade.objects.create(name=name, level=level, description=description)
                        messages.success(request, f'Grade {name} created successfully!')
                except ValueError:
                    messages.error(request, 'Invalid grade level.')
            else:
                messages.error(request, 'Please provide grade name and level.')
        
        elif 'create_section' in request.POST:
            grade_id = request.POST.get('grade')
            section = request.POST.get('section')
            academic_year = request.POST.get('academic_year', '2024-2025')
            
            if grade_id and section:
                grade = Grade.objects.get(id=grade_id)
                if ClassSection.objects.filter(grade=grade, section=section, academic_year=academic_year).exists():
                    messages.warning(request, f'Section {section} already exists for {grade.name}!')
                else:
                    ClassSection.objects.create(grade=grade, section=section, academic_year=academic_year)
                    messages.success(request, f'Section {section} created for {grade.name}!')
            else:
                messages.error(request, 'Please select a grade and enter section name.')
        
        return redirect('manage_grades')
    
    return render(request, 'principal/manage_grades.html', {
        'grades': grades,
        'academic_year': academic_year
    })


@login_required
def delete_grade(request, grade_id):
    """Delete a grade"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    grade = get_object_or_404(Grade, id=grade_id)
    grade_name = grade.name
    grade.delete()
    messages.success(request, f'Grade {grade_name} deleted successfully!')
    return redirect('manage_grades')


@login_required
def delete_section(request, section_id):
    """Delete a section"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    section = get_object_or_404(ClassSection, id=section_id)
    section_name = str(section)
    section.delete()
    messages.success(request, f'Section {section_name} deleted successfully!')
    return redirect('manage_grades')


@login_required
def add_faculty(request):
    """Add a new faculty member"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        phone = request.POST.get('phone', '')
        employee_id = request.POST.get('employee_id', '')
        department = request.POST.get('department', '')
        qualification = request.POST.get('qualification', '')
        specialization = request.POST.get('specialization', '')
        subject_ids = request.POST.getlist('subjects')
        
        if not all([first_name, username, email, password]):
            messages.error(request, 'Please fill in all required fields.')
            return redirect('add_faculty')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists. Please choose a different username.')
            return redirect('add_faculty')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists. Please use a different email.')
            return redirect('add_faculty')
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role='faculty'
        )
        
        # Create faculty profile
        faculty_profile = FacultyProfile.objects.create(
            user=user,
            employee_id=employee_id,
            department=department,
            qualification=qualification,
            specialization=specialization
        )
        
        # Assign subjects to faculty
        for subject_id in subject_ids:
            subject = Subject.objects.get(id=subject_id)
            user.subjects.add(subject)
        
        messages.success(request, f'Faculty member {first_name} {last_name} added successfully!')
        return redirect('add_faculty')
    
    subjects = Subject.objects.all()
    return render(request, 'principal/add_faculty.html', {'subjects': subjects})


@login_required
def add_students(request):
    """Add students - single or bulk upload"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    grades = Grade.objects.all()
    streams = Stream.objects.all()
    
    if request.method == 'POST':
        if 'add_single' in request.POST:
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            username = request.POST.get('username')
            email = request.POST.get('email')
            password = request.POST.get('password')
            student_id = request.POST.get('student_id', '')
            grade = request.POST.get('grade')
            section = request.POST.get('section', '')
            stream_id = request.POST.get('stream')
            
            if not all([first_name, username, email, password, grade]):
                messages.error(request, 'Please fill in all required fields.')
                return redirect('add_students')
            
            if User.objects.filter(username=username).exists():
                messages.error(request, 'Username already exists.')
                return redirect('add_students')
            
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role='student'
            )
            
            grade_obj = Grade.objects.get(id=grade)
            stream = Stream.objects.get(id=stream_id) if stream_id else None
            
            StudentProfile.objects.create(
                user=user,
                student_id=student_id,
                grade=grade_obj.name,
                section=section,
                stream=stream
            )
            
            messages.success(request, f'Student {first_name} {last_name} added successfully!')
            return redirect('add_students')
        
        elif 'bulk_upload' in request.POST:
            csv_file = request.FILES.get('csv_file')
            
            if not csv_file:
                messages.error(request, 'Please select a CSV file.')
                return redirect('add_students')
            
            if not csv_file.name.endswith('.csv'):
                messages.error(request, 'Please upload a CSV file.')
                return redirect('add_students')
            
            try:
                decoded = csv_file.read().decode('utf-8').splitlines()
                reader = csv.reader(decoded)
                next(reader)
                
                added_count = 0
                error_count = 0
                errors = []
                
                for row in reader:
                    if len(row) >= 6:
                        try:
                            first_name = row[0].strip()
                            last_name = row[1].strip()
                            username = row[2].strip()
                            email = row[3].strip()
                            student_id = row[4].strip()
                            grade = row[5].strip()
                            section = row[6].strip() if len(row) > 6 else ''
                            stream_code = row[7].strip() if len(row) > 7 else ''
                            
                            if User.objects.filter(username=username).exists():
                                error_count += 1
                                errors.append(f"Username {username} already exists")
                                continue
                            
                            user = User.objects.create_user(
                                username=username,
                                email=email,
                                password='student123',
                                first_name=first_name,
                                last_name=last_name,
                                role='student'
                            )
                            
                            stream = None
                            if stream_code:
                                stream = Stream.objects.filter(code=stream_code).first()
                            
                            StudentProfile.objects.create(
                                user=user,
                                student_id=student_id,
                                grade=grade,
                                section=section,
                                stream=stream
                            )
                            added_count += 1
                        except Exception as e:
                            error_count += 1
                            errors.append(f"Error: {str(e)}")
                
                if added_count > 0:
                    messages.success(request, f'Successfully added {added_count} students!')
                if error_count > 0:
                    messages.warning(request, f'{error_count} errors')
                    
            except Exception as e:
                messages.error(request, f'Error processing CSV file: {str(e)}')
            
            return redirect('add_students')
    
    return render(request, 'principal/add_students.html', {
        'grades': grades,
        'streams': streams
    })


@login_required
def delete_student(request, student_id):
    """Delete a student"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    student = get_object_or_404(StudentProfile, id=student_id)
    student_name = student.user.get_full_name()
    student.delete()
    messages.success(request, f'Student {student_name} deleted successfully!')
    return redirect('principal_all_students')


@login_required
def delete_faculty(request, faculty_id):
    """Delete a faculty member"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    faculty = get_object_or_404(FacultyProfile, id=faculty_id)
    faculty_name = faculty.user.get_full_name()
    faculty.delete()
    messages.success(request, f'Faculty {faculty_name} deleted successfully!')
    return redirect('principal_all_faculty')


@login_required
def assign_subjects(request):
    """Assign subjects to class sections and faculty"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    class_sections = ClassSection.objects.all().select_related('grade')
    subjects = Subject.objects.all()
    faculty_list = User.objects.filter(role='faculty')
    
    if request.method == 'POST':
        section_id = request.POST.get('section_id')
        subject_ids = request.POST.getlist('subjects')
        
        if section_id:
            class_section = ClassSection.objects.get(id=section_id)
            class_section.subjects.clear()
            for subject_id in subject_ids:
                subject = Subject.objects.get(id=subject_id)
                class_section.subjects.add(subject)
            messages.success(request, f'Subjects assigned to {class_section} successfully!')
            return redirect('assign_subjects')
    
    section_subjects = {}
    for section in class_sections:
        section_subjects[section.id] = list(section.subjects.values_list('id', flat=True))
    
    context = {
        'class_sections': class_sections,
        'subjects': subjects,
        'section_subjects': section_subjects,
        'faculty_list': faculty_list,
    }
    return render(request, 'principal/assign_subjects.html', context)


@login_required
def assign_faculty_subjects(request):
    """Assign subjects to faculty members"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    if request.method == 'POST':
        faculty_id = request.POST.get('faculty_id')
        subject_ids = request.POST.getlist('subjects')
        
        if faculty_id:
            faculty = User.objects.get(id=faculty_id)
            faculty.subjects.clear()
            for subject_id in subject_ids:
                subject = Subject.objects.get(id=subject_id)
                faculty.subjects.add(subject)
            messages.success(request, f'Subjects assigned to {faculty.get_full_name()} successfully!')
            return redirect('assign_subjects')
    
    return redirect('assign_subjects')
