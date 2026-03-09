from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.db import models
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
import csv
from accounts.models import StudentProfile, FacultyProfile, PrincipalProfile, ParentProfile, User, Stream
from accounts.decorators import principal_required
from academics.models import Event, ClassSection, Grade, Subject
from assessments.models import Assessment, Result
from attendance.models import Attendance, AttendanceSummary


@login_required
@principal_required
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
    
    context = {
        'principal_profile': principal_profile,
        'total_students': total_students,
        'total_faculty': total_faculty,
        'events': events,
        'recent_results': recent_results,
    }
    return render(request, 'principal/dashboard.html', context)


@login_required
@principal_required
def principal_search_student(request):
    """Principal search student by ID"""
    student = None
    results = None
    attendance_records = None
    
    student_id = request.GET.get('student_id')
    if student_id:
        student = StudentProfile.objects.filter(student_id=student_id).first()
        if student:
            # Get results
            results = Result.objects.filter(student=student).order_by('-recorded_at')
            # Get attendance
            attendance_records = Attendance.objects.filter(student=student).order_by('-date')[:30]
    
    return render(request, 'principal/student_search.html', {
        'student': student,
        'results': results,
        'attendance_records': attendance_records,
    })


@login_required
@principal_required
def principal_student_detail(request, student_id):
    """Principal view student details"""
    student = get_object_or_404(StudentProfile, id=student_id)
    
    # Get all related data
    results = Result.objects.filter(student=student).order_by('-recorded_at')
    attendances = Attendance.objects.filter(student=student).order_by('-date')[:30]
    summaries = AttendanceSummary.objects.filter(student=student).order_by('-year', '-month')
    
    return render(request, 'principal/student_detail.html', {
        'student': student,
        'results': results,
        'attendances': attendances,
        'summaries': summaries,
    })


@login_required
@principal_required
def principal_all_students(request):
    """Principal view all students"""
    students = StudentProfile.objects.all().select_related('user')
    return render(request, 'principal/all_students.html', {'students': students})


@login_required
@principal_required
def principal_all_faculty(request):
    """Principal view all faculty"""
    faculty = FacultyProfile.objects.all().select_related('user')
    return render(request, 'principal/all_faculty.html', {'faculty': faculty})


# ==================== Edit Student View ====================

@login_required
def edit_student(request, student_id):
    """Edit student details"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    student = get_object_or_404(StudentProfile, id=student_id)
    grades = Grade.objects.all()
    streams = Stream.objects.all()
    
    if request.method == 'POST':
        # Get user data
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone', '')
        student_id_num = request.POST.get('student_id', '')
        grade = request.POST.get('grade')
        section = request.POST.get('section', '')
        stream_id = request.POST.get('stream')
        
        # Parent details
        parent_first_name = request.POST.get('parent_first_name', '')
        parent_last_name = request.POST.get('parent_last_name', '')
        parent_username = request.POST.get('parent_username', '')
        parent_email = request.POST.get('parent_email', '')
        parent_phone = request.POST.get('parent_phone', '')
        
        # Validate required fields
        if not all([first_name, email, grade]):
            messages.error(request, 'Please fill in all required fields.')
            return redirect('edit_student', student_id=student_id)
        
        # Update student user
        user = student.user
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.phone = phone
        user.save()
        
        # Update student profile
        grade_obj = Grade.objects.get(id=grade)
        stream = Stream.objects.get(id=stream_id) if stream_id else None
        
        student.student_id = student_id_num
        student.grade = grade_obj.name
        student.section = section
        student.stream = stream
        student.save()
        
        # Handle parent update
        if parent_first_name and parent_username:
            # Check if parent exists by username
            parent_user = None
            if User.objects.filter(username=parent_username).exists():
                parent_user = User.objects.get(username=parent_username)
                # Update existing parent
                parent_user.first_name = parent_first_name
                parent_user.last_name = parent_last_name
                parent_user.email = parent_email if parent_email else parent_user.email
                parent_user.phone = parent_phone if parent_phone else parent_user.phone
                parent_user.save()
            else:
                # Create new parent user
                parent_user = User.objects.create_user(
                    username=parent_username,
                    email=parent_email if parent_email else f"{parent_username}@parent.com",
                    password='parent123',  # Default password
                    first_name=parent_first_name,
                    last_name=parent_last_name,
                    phone=parent_phone,
                    role='parent'
                )
                # Create parent profile
                ParentProfile.objects.create(user=parent_user)
            
            # Link parent to student
            if parent_user:
                student.parent = parent_user
                student.save()
                
                # Add student to parent's children
                try:
                    parent_profile = parent_user.parent_profile
                    parent_profile.children.add(student)
                except ParentProfile.DoesNotExist:
                    pass
        
        messages.success(request, f'Student {first_name} {last_name} updated successfully!')
        return redirect('principal_student_detail', student_id=student_id)
    
    return render(request, 'principal/edit_student.html', {
        'student': student,
        'grades': grades,
        'streams': streams
    })


# ==================== Edit Faculty View ====================

@login_required
def edit_faculty(request, faculty_id):
    """Edit faculty details"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    faculty = get_object_or_404(FacultyProfile, id=faculty_id)
    
    if request.method == 'POST':
        # Get user data
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone', '')
        address = request.POST.get('address', '')
        employee_id = request.POST.get('employee_id', '')
        department = request.POST.get('department', '')
        qualification = request.POST.get('qualification', '')
        specialization = request.POST.get('specialization', '')
        date_of_joining = request.POST.get('date_of_joining')
        
        # Validate required fields
        if not all([first_name, email]):
            messages.error(request, 'Please fill in all required fields.')
            return redirect('edit_faculty', faculty_id=faculty_id)
        
        # Update user
        user = faculty.user
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.phone = phone
        user.address = address
        user.save()
        
        # Update faculty profile
        faculty.employee_id = employee_id
        faculty.department = department
        faculty.qualification = qualification
        faculty.specialization = specialization
        
        # Parse date of joining
        from datetime import datetime
        try:
            faculty.date_of_joining = datetime.strptime(date_of_joining, '%Y-%m-%d').date() if date_of_joining else None
        except ValueError:
            faculty.date_of_joining = None
        
        faculty.save()
        
        messages.success(request, f'Faculty {first_name} {last_name} updated successfully!')
        return redirect('principal_faculty_detail', faculty_id=faculty_id)
    
    return render(request, 'principal/edit_faculty.html', {'faculty': faculty})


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
@principal_required
def principal_faculty_detail(request, faculty_id):
    """Principal view faculty details"""
    from academics.models import ClassSchedule
    
    faculty = get_object_or_404(FacultyProfile, id=faculty_id)
    
    # Get faculty's classes through ClassSchedule
    class_schedules = ClassSchedule.objects.filter(teacher=faculty.user).select_related('class_section', 'subject')
    
    # Get unique class sections from schedules
    class_sections = []
    seen_sections = set()
    for schedule in class_schedules:
        if schedule.class_section.id not in seen_sections:
            class_sections.append(schedule.class_section)
            seen_sections.add(schedule.class_section.id)
    
    # Get faculty's assessments
    assessments = Assessment.objects.filter(created_by=faculty.user).order_by('-created_at')
    
    # Get faculty's results entry
    results = Result.objects.filter(recorded_by=faculty.user).order_by('-recorded_at')[:20]
    
    return render(request, 'principal/faculty_detail.html', {
        'faculty': faculty,
        'class_sections': class_sections,
        'assessments': assessments,
        'results': results,
    })


@login_required
@principal_required
def principal_attendance(request):
    """Principal view attendance overview - redirects to dashboard"""
    return redirect('principal_attendance_dashboard')


@login_required
@principal_required
def principal_attendance_dashboard(request):
    """Principal attendance dashboard with comprehensive analytics"""
    import datetime
    from django.db.models import Count, Avg, Q, F
    from django.db.models.functions import ExtractMonth, ExtractYear
    
    today = datetime.date.today()
    
    # ========== 1. Overall Attendance Summary ==========
    total_students = StudentProfile.objects.count()
    
    # Calculate overall attendance percentage (last 30 days)
    thirty_days_ago = today - datetime.timedelta(days=30)
    recent_attendances = Attendance.objects.filter(date__gte=thirty_days_ago)
    
    if total_students > 0:
        total_possible = total_students * 30  # 30 days
        total_present = recent_attendances.filter(status__in=['present', 'late']).count()
        overall_attendance = round((total_present / total_possible) * 100, 1) if total_possible > 0 else 0
    else:
        overall_attendance = 0
    
    # Students below 75% (from attendance summaries or calculated)
    below_75_count = 0
    # Get students with low attendance from recent records
    student_attendance = recent_attendances.values('student').annotate(
        present_count=Count('id', filter=Q(status__in=['present', 'late']))
    )
    for sa in student_attendance:
        if (sa['present_count'] / 30 * 100) < 75:
            below_75_count += 1
    
    # Today's absent count
    today_absent = Attendance.objects.filter(date=today, status='absent').count()
    today_present = Attendance.objects.filter(date=today, status__in=['present', 'late']).count()
    
    # ========== 2. Branch-wise (Stream) Attendance ==========
    streams = Stream.objects.all()
    branch_data = []
    
    for stream in streams:
        stream_students = StudentProfile.objects.filter(stream=stream)
        student_count = stream_students.count()
        
        if student_count > 0:
            # Calculate average attendance for this stream (last 30 days)
            stream_attendances = recent_attendances.filter(student__in=stream_students)
            stream_total_possible = student_count * 30
            stream_present = stream_attendances.filter(status__in=['present', 'late']).count()
            avg_attendance = round((stream_present / stream_total_possible) * 100, 1) if stream_total_possible > 0 else 0
            
            # Count below 75%
            below_75 = 0
            stream_student_att = stream_attendances.values('student').annotate(
                present_count=Count('id', filter=Q(status__in=['present', 'late']))
            )
            for sa in stream_student_att:
                if (sa['present_count'] / 30 * 100) < 75:
                    below_75 += 1
            
            branch_data.append({
                'name': stream.get_name_display() if stream.name else stream.code,
                'code': stream.code,
                'students': student_count,
                'avg_attendance': avg_attendance,
                'below_75': below_75,
                'stream_id': stream.id
            })
    
    # ========== 3. Section-wise Drill Down ==========
    from academics.models import ClassSection
    section_data = []
    
    # Get unique grade-section combinations
    sections = ClassSection.objects.all().select_related('grade')
    
    for section in sections:
        section_students = StudentProfile.objects.filter(grade=section.grade.name, section=section.section)
        student_count = section_students.count()
        
        if student_count > 0:
            section_attendances = recent_attendances.filter(student__in=section_students)
            section_total_possible = student_count * 30
            section_present = section_attendances.filter(status__in=['present', 'late']).count()
            avg_attendance = round((section_present / section_total_possible) * 100, 1) if section_total_possible > 0 else 0
            
            # Count below 75%
            below_75 = 0
            section_student_att = section_attendances.values('student').annotate(
                present_count=Count('id', filter=Q(status__in=['present', 'late']))
            )
            for sa in section_student_att:
                if (sa['present_count'] / 30 * 100) < 75:
                    below_75 += 1
            
            section_data.append({
                'grade': section.grade.name,
                'section': section.section,
                'students': student_count,
                'avg_attendance': avg_attendance,
                'below_75': below_75,
                'section_id': section.id
            })
    
    # ========== 4. Low Attendance Students List ==========
    filter_threshold = request.GET.get('threshold', '75')
    threshold = int(filter_threshold)
    
    # Get all students with their attendance percentages
    low_attendance_students = []
    
    # Get all students with attendance in last 30 days
    all_students_with_att = recent_attendances.values('student').annotate(
        present_count=Count('id', filter=Q(status__in=['present', 'late'])),
        total_count=Count('id')
    )
    
    for sa in all_students_with_att:
        attendance_pct = round((sa['present_count'] / 30) * 100, 1) if sa['total_count'] > 0 else 0
        if attendance_pct < threshold:
            try:
                student = StudentProfile.objects.select_related('user', 'parent').get(id=sa['student'])
                parent_phone = student.parent.phone if student.parent else 'N/A'
                low_attendance_students.append({
                    'id': student.id,
                    'name': student.user.get_full_name() or student.user.username,
                    'roll_no': student.student_id or 'N/A',
                    'branch': student.stream.get_name_display() if student.stream else 'N/A',
                    'attendance_pct': attendance_pct,
                    'parent_phone': parent_phone
                })
            except StudentProfile.DoesNotExist:
                pass
    
    # Sort by attendance percentage ascending
    low_attendance_students.sort(key=lambda x: x['attendance_pct'])
    
    # ========== 5. Monthly Attendance Trend ==========
    monthly_trend = []
    for i in range(5, -1, -1):  # Last 6 months
        month_date = today.replace(day=1) - datetime.timedelta(days=i*30)
        month = month_date.month
        year = month_date.year
        
        month_attendances = Attendance.objects.filter(date__year=year, date__month=month)
        month_total_possible = total_students * 30  # Approximate
        month_present = month_attendances.filter(status__in=['present', 'late']).count()
        
        if month_total_possible > 0:
            month_pct = round((month_present / month_total_possible) * 100, 1)
        else:
            month_pct = 0
        
        monthly_trend.append({
            'month': month_date.strftime('%b'),
            'year': year,
            'percentage': month_pct
        })
    
    # ========== 6. Today's Attendance Snapshot ==========
    total_today = Attendance.objects.filter(date=today).count()
    if total_today == 0:
        # If no attendance marked today, show placeholder
        total_today = total_students
        today_present_pct = 0
    else:
        today_present_pct = round((today_present / total_today) * 100, 1) if total_today > 0 else 0
    
    # Today's absent students list
    absent_today = Attendance.objects.filter(date=today, status='absent').select_related('student__user')
    absent_students_list = [
        {
            'name': a.student.user.get_full_name(),
            'student_id': a.student.student_id,
            'grade': a.student.grade
        }
        for a in absent_today
    ]
    
    # ========== 7. Alerts & Comparisons ==========
    # Red alert if more than 20% absent today
    absent_pct_today = round((today_absent / total_students) * 100, 1) if total_students > 0 else 0
    red_alert = absent_pct_today > 20
    
    # Highlight lowest branch
    lowest_branch = min(branch_data, key=lambda x: x['avg_attendance']) if branch_data else None
    
    # Compare this month vs last month
    current_month = today.month
    current_year = today.year
    
    if current_month == 1:
        last_month = 12
        last_year = current_year - 1
    else:
        last_month = current_month - 1
        last_year = current_year
    
    # Current month attendance
    current_month_att = Attendance.objects.filter(date__year=current_year, date__month=current_month)
    curr_month_total = total_students * today.day
    curr_month_present = current_month_att.filter(status__in=['present', 'late']).count()
    curr_month_pct = round((curr_month_present / curr_month_total) * 100, 1) if curr_month_total > 0 else 0
    
    # Last month attendance
    last_month_att = Attendance.objects.filter(date__year=last_year, date__month=last_month)
    import calendar
    last_month_days = calendar.monthrange(last_year, last_month)[1]
    last_month_total = total_students * last_month_days
    last_month_present = last_month_att.filter(status__in=['present', 'late']).count()
    last_month_pct = round((last_month_present / last_month_total) * 100, 1) if last_month_total > 0 else 0
    
    month_comparison = curr_month_pct - last_month_pct
    
    # Handle branch filter for section drill-down
    selected_stream = request.GET.get('stream')
    filtered_sections = section_data
    if selected_stream:
        try:
            stream_obj = Stream.objects.get(id=selected_stream)
            filtered_sections = [s for s in section_data if stream_obj.code.lower() in s['grade'].lower()]
        except Stream.DoesNotExist:
            pass
    
    context = {
        # 1. Overall Summary
        'overall_attendance': overall_attendance,
        'total_students': total_students,
        'below_75_count': below_75_count,
        'today_absent': today_absent,
        
        # 2. Branch-wise
        'branch_data': branch_data,
        
        # 3. Section-wise
        'section_data': filtered_sections[:20],  # Limit to 20 for display
        'selected_stream': selected_stream,
        
        # 4. Low Attendance Students
        'low_attendance_students': low_attendance_students[:50],  # Limit to 50
        'filter_threshold': threshold,
        
        # 5. Monthly Trend
        'monthly_trend': monthly_trend,
        
        # 6. Today's Snapshot
        'today_present': today_present,
        'today_absent': today_absent,
        'today_total': total_students,
        'today_percentage': today_present_pct,
        'absent_students_list': absent_students_list[:20],  # Limit to 20
        
        # 7. Alerts & Comparisons
        'red_alert': red_alert,
        'absent_pct_today': absent_pct_today,
        'lowest_branch': lowest_branch,
        'month_comparison': month_comparison,
        'curr_month_pct': curr_month_pct,
        'last_month_pct': last_month_pct,
    }
    return render(request, 'principal/attendance.html', context)


@login_required
@principal_required
def principal_attendance_export(request):
    """Export attendance reports"""
    import datetime
    from django.db.models import Count, Q
    
    export_type = request.GET.get('type', 'summary')
    today = datetime.date.today()
    thirty_days_ago = today - datetime.timedelta(days=30)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="attendance_report_{today}.csv"'
    
    writer = csv.writer(response)
    
    if export_type == 'below_75':
        writer.writerow(['Student Name', 'Roll No', 'Branch', 'Attendance %', 'Parent Phone'])
        
        recent_attendances = Attendance.objects.filter(date__gte=thirty_days_ago)
        student_attendance = recent_attendances.values('student').annotate(
            present_count=Count('id', filter=Q(status__in=['present', 'late']))
        )
        
        for sa in student_attendance:
            attendance_pct = round((sa['present_count'] / 30) * 100, 1)
            if attendance_pct < 75:
                try:
                    student = StudentProfile.objects.select_related('user', 'parent').get(id=sa['student'])
                    parent_phone = student.parent.phone if student.parent else 'N/A'
                    writer.writerow([
                        student.user.get_full_name(),
                        student.student_id or '',
                        student.stream.get_name_display() if student.stream else 'N/A',
                        f"{attendance_pct}%",
                        parent_phone
                    ])
                except StudentProfile.DoesNotExist:
                    pass
    
    elif export_type == 'branch':
        writer.writerow(['Branch', 'Total Students', 'Avg Attendance %', 'Below 75% Count'])
        
        for stream in Stream.objects.all():
            stream_students = StudentProfile.objects.filter(stream=stream)
            student_count = stream_students.count()
            
            if student_count > 0:
                stream_attendances = recent_attendances.filter(student__in=stream_students)
                stream_total_possible = student_count * 30
                stream_present = stream_attendances.filter(status__in=['present', 'late']).count()
                avg_attendance = round((stream_present / stream_total_possible) * 100, 1) if stream_total_possible > 0 else 0
                
                below_75 = 0
                stream_student_att = stream_attendances.values('student').annotate(
                    present_count=Count('id', filter=Q(status__in=['present', 'late']))
                )
                for sa in stream_student_att:
                    if (sa['present_count'] / 30 * 100) < 75:
                        below_75 += 1
                
                writer.writerow([
                    stream.get_name_display() if stream.name else stream.code,
                    student_count,
                    f"{avg_attendance}%",
                    below_75
                ])
    
    elif export_type == 'today':
        writer.writerow(['Student Name', 'Student ID', 'Grade', 'Status'])
        
        attendances = Attendance.objects.filter(date=today).select_related('student__user')
        for att in attendances:
            writer.writerow([
                att.student.user.get_full_name(),
                att.student.student_id or '',
                att.student.grade or '',
                att.get_status_display()
            ])
        
        # Add absent count summary
        absent_count = attendances.filter(status='absent').count()
        writer.writerow([])
        writer.writerow(['Total Absent', absent_count])
    
    else:  # summary
        writer.writerow(['Metric', 'Value'])
        
        total_students = StudentProfile.objects.count()
        recent_attendances = Attendance.objects.filter(date__gte=thirty_days_ago)
        
        total_possible = total_students * 30
        total_present = recent_attendances.filter(status__in=['present', 'late']).count()
        overall_attendance = round((total_present / total_possible) * 100, 1) if total_possible > 0 else 0
        
        writer.writerow(['Overall College Attendance', f"{overall_attendance}%"])
        writer.writerow(['Total Students', total_students])
        writer.writerow(['Report Date', today])
        
        # Below 75 count
        below_75 = 0
        student_attendance = recent_attendances.values('student').annotate(
            present_count=Count('id', filter=Q(status__in=['present', 'late']))
        )
        for sa in student_attendance:
            if (sa['present_count'] / 30 * 100) < 75:
                below_75 += 1
        writer.writerow(['Below 75% Students', below_75])
        
        # Today's absent
        today_absent = Attendance.objects.filter(date=today, status='absent').count()
        writer.writerow(['Today Absent', today_absent])
    
    return response


@login_required
@principal_required
def principal_events(request):
    """Principal events view"""
    events = Event.objects.all().order_by('-start_date')
    class_sections = ClassSection.objects.all()
    return render(request, 'principal/events.html', {'events': events, 'class_sections': class_sections})


@login_required
@principal_required
def principal_create_event(request):
    """Principal create event"""
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        event_type = request.POST.get('event_type', 'other')
        start_date_str = request.POST.get('start_date')
        end_date_str = request.POST.get('end_date')
        for_grades_id = request.POST.get('for_grades')
        image = request.FILES.get('image')
        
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
            image=image,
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
@principal_required
def delete_event(request, event_id):
    """Delete an event"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    event = get_object_or_404(Event, id=event_id)
    event_title = event.title
    event.delete()
    messages.success(request, f'Event "{event_title}" deleted successfully!')
    return redirect('principal_events')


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
                # Check if stream already exists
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
                # Check if subject already exists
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
    academic_year = '2024-2025'  # Default academic year
    
    if request.method == 'POST':
        # Create new grade
        if 'create_grade' in request.POST:
            name = request.POST.get('name')
            level = request.POST.get('level')
            description = request.POST.get('description', '')
            
            if name and level:
                try:
                    level = int(level)
                    # Check if grade with same level already exists
                    if Grade.objects.filter(level=level).exists():
                        messages.warning(request, f'Grade with level {level} already exists!')
                    else:
                        Grade.objects.create(name=name, level=level, description=description)
                        messages.success(request, f'Grade {name} created successfully!')
                except ValueError:
                    messages.error(request, 'Invalid grade level.')
            else:
                messages.error(request, 'Please provide grade name and level.')
        
        # Create new section for a grade
        elif 'create_section' in request.POST:
            grade_id = request.POST.get('grade')
            section = request.POST.get('section')
            academic_year = request.POST.get('academic_year', '2024-2025')
            
            if grade_id and section:
                grade = Grade.objects.get(id=grade_id)
                # Check if section already exists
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
        # Get user data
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
        
        # Validate required fields
        if not all([first_name, username, email, password]):
            messages.error(request, 'Please fill in all required fields.')
            return redirect('add_faculty')
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists. Please choose a different username.')
            return redirect('add_faculty')
        
        # Check if email already exists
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
        FacultyProfile.objects.create(
            user=user,
            employee_id=employee_id,
            department=department,
            qualification=qualification,
            specialization=specialization
        )
        
        messages.success(request, f'Faculty member {first_name} {last_name} added successfully!')
        return redirect('add_faculty')
    
    return render(request, 'principal/add_faculty.html')


@login_required
def add_students(request):
    """Add students - single or bulk upload"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    grades = Grade.objects.all()
    streams = Stream.objects.all()
    
    if request.method == 'POST':
        # Single student addition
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
            
            # Parent details
            parent_first_name = request.POST.get('parent_first_name', '')
            parent_last_name = request.POST.get('parent_last_name', '')
            parent_username = request.POST.get('parent_username', '')
            parent_password = request.POST.get('parent_password', 'parent123')
            parent_email = request.POST.get('parent_email', '')
            parent_phone = request.POST.get('parent_phone', '')
            parent_occupation = request.POST.get('parent_occupation', '')
            
            # Validate required fields
            if not all([first_name, username, email, password, grade]):
                messages.error(request, 'Please fill in all required fields.')
                return redirect('add_students')
            
            # Check if username already exists
            if User.objects.filter(username=username).exists():
                messages.error(request, 'Username already exists.')
                return redirect('add_students')
            
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role='student'
            )
            
            # Get grade and stream
            grade_obj = Grade.objects.get(id=grade)
            stream = Stream.objects.get(id=stream_id) if stream_id else None
            
            parent_user = None
            # Create parent user if parent details are provided
            if parent_first_name and parent_username:
                # Check if parent username already exists
                if not User.objects.filter(username=parent_username).exists():
                    parent_user = User.objects.create_user(
                        username=parent_username,
                        email=parent_email if parent_email else f"{parent_username}@parent.com",
                        password='parent123',  # Default password
                        first_name=parent_first_name,
                        last_name=parent_last_name,
                        phone=parent_phone,
                        role='parent'
                    )
                    
                    # Create parent profile with occupation
                    if parent_occupation:
                        ParentProfile.objects.create(
                            user=parent_user,
                            occupation=parent_occupation
                        )
                else:
                    # Use existing parent user
                    parent_user = User.objects.filter(username=parent_username).first()
            
            # Create student profile
            student_profile = StudentProfile.objects.create(
                user=user,
                student_id=student_id,
                grade=grade_obj.name,
                section=section,
                stream=stream,
                parent=parent_user
            )
            
            # Link parent to student if parent exists
            if parent_user:
                try:
                    parent_profile = parent_user.parent_profile
                    parent_profile.children.add(student_profile)
                except ParentProfile.DoesNotExist:
                    # Create parent profile if it doesn't exist
                    parent_profile = ParentProfile.objects.create(
                        user=parent_user,
                        occupation=parent_occupation
                    )
                    parent_profile.children.add(student_profile)
            
            messages.success(request, f'Student {first_name} {last_name} added successfully!')
            if parent_user:
                messages.success(request, f'Parent account also created for {parent_first_name} {parent_last_name}!')
            return redirect('add_students')
        
        # Bulk upload via CSV
        elif 'bulk_upload' in request.POST:
            csv_file = request.FILES.get('csv_file')
            
            if not csv_file:
                messages.error(request, 'Please select a CSV file.')
                return redirect('add_students')
            
            # Check if it's a CSV file
            if not csv_file.name.endswith('.csv'):
                messages.error(request, 'Please upload a CSV file.')
                return redirect('add_students')
            
            # Read and process CSV
            try:
                decoded = csv_file.read().decode('utf-8').splitlines()
                reader = csv.reader(decoded)
                next(reader)  # Skip header row
                
                added_count = 0
                parents_added_count = 0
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
                            
                            # Parent details (optional columns 8-13)
                            parent_first_name = row[8].strip() if len(row) > 8 else ''
                            parent_last_name = row[9].strip() if len(row) > 9 else ''
                            parent_username = row[10].strip() if len(row) > 10 else ''
                            parent_email = row[11].strip() if len(row) > 11 else ''
                            parent_phone = row[12].strip() if len(row) > 12 else ''
                            parent_occupation = row[13].strip() if len(row) > 13 else ''
                            
                            # Skip if username exists
                            if User.objects.filter(username=username).exists():
                                error_count += 1
                                errors.append(f"Username {username} already exists")
                                continue
                            
                            # Create user
                            user = User.objects.create_user(
                                username=username,
                                email=email,
                                password='student123',  # Default password
                                first_name=first_name,
                                last_name=last_name,
                                role='student'
                            )
                            
                            # Get stream
                            stream = None
                            if stream_code:
                                stream = Stream.objects.filter(code=stream_code).first()
                            
                            parent_user = None
                            # Create parent user if parent details are provided
                            if parent_first_name and parent_username:
                                # Check if parent username already exists
                                if not User.objects.filter(username=parent_username).exists():
                                    parent_user = User.objects.create_user(
                                        username=parent_username,
                                        email=parent_email if parent_email else f"{parent_username}@parent.com",
                                        password='parent123',  # Default password
                                        first_name=parent_first_name,
                                        last_name=parent_last_name,
                                        phone=parent_phone,
                                        role='parent'
                                    )
                                    
                                    # Create parent profile with occupation
                                    if parent_occupation:
                                        ParentProfile.objects.create(
                                            user=parent_user,
                                            occupation=parent_occupation
                                        )
                                    parents_added_count += 1
                                else:
                                    # Use existing parent user
                                    parent_user = User.objects.filter(username=parent_username).first()
                            
                            # Create student profile
                            student_profile = StudentProfile.objects.create(
                                user=user,
                                student_id=student_id,
                                grade=grade,
                                section=section,
                                stream=stream,
                                parent=parent_user
                            )
                            
                            # Link parent to student if parent exists
                            if parent_user:
                                try:
                                    parent_profile = parent_user.parent_profile
                                    parent_profile.children.add(student_profile)
                                except ParentProfile.DoesNotExist:
                                    # Create parent profile if it doesn't exist
                                    parent_profile = ParentProfile.objects.create(
                                        user=parent_user,
                                        occupation=parent_occupation
                                    )
                                    parent_profile.children.add(student_profile)
                            
                            added_count += 1
                        except Exception as e:
                            error_count += 1
                            errors.append(f"Error processing row: {str(e)}")
                
                if added_count > 0:
                    messages.success(request, f'Successfully added {added_count} students!')
                if parents_added_count > 0:
                    messages.success(request, f'Successfully created {parents_added_count} parent accounts!')
                if error_count > 0:
                    messages.warning(request, f'{error_count} errors: {", ".join(errors[:3])}')
                    
            except Exception as e:
                messages.error(request, f'Error processing CSV file: {str(e)}')
            
            return redirect('add_students')
    
    return render(request, 'principal/add_students.html', {
        'grades': grades,
        'streams': streams
    })


@login_required
def assign_subjects(request):
    """Assign subjects to class sections"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    class_sections = ClassSection.objects.all().select_related('grade')
    subjects = Subject.objects.all()
    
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
    
    # Prepare section-subject mapping
    section_subjects = {}
    for section in class_sections:
        section_subjects[section.id] = list(section.subjects.values_list('id', flat=True))
    
    context = {
        'class_sections': class_sections,
        'subjects': subjects,
        'section_subjects': section_subjects,
    }
    return render(request, 'principal/assign_subjects.html', context)


# ==================== Reports & Analytics ====================

@login_required
def generate_reports(request):
    """Generate various reports"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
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
    
    return response


@login_required
def branch_performance(request):
    """View branch-wise (stream) performance"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    stream_performance = []
    for stream in Stream.objects.all():
        students = StudentProfile.objects.filter(stream=stream)
        student_count = students.count()
        
        if student_count > 0:
            results = Result.objects.filter(student__in=students)
            avg_percentage = results.aggregate(avg=models.Avg('percentage'))['avg'] or 0
            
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
    
    days = int(request.GET.get('days', 30))
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=days)
    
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
    
    context = {
        'days': days,
        'start_date': start_date,
        'end_date': end_date,
        'daily_attendance': daily_attendance,
        'grade_attendance': grade_attendance,
    }
    return render(request, 'principal/attendance_analytics.html', context)


@login_required
def lock_marks(request):
    """Lock/unlock marks for assessments"""
    if request.user.role != 'principal':
        messages.error(request, 'Access denied.')
        return redirect('principal_dashboard')
    
    assessments = Assessment.objects.all().order_by('-created_at')
    
    assessment_results = {}
    for assessment in assessments:
        results = Result.objects.filter(assessment=assessment)
        total_results = results.count()
        graded_count = results.exclude(marks_obtained__isnull=True).count()
        
        assessment_results[assessment.id] = {
            'assessment': assessment,
            'total_results': total_results,
            'graded_count': graded_count,
        }
    
    context = {
        'assessments': assessments,
        'assessment_results': assessment_results,
    }
    return render(request, 'principal/lock_marks.html', context)


