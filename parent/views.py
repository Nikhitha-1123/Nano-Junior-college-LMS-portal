from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from accounts.models import StudentProfile, ParentProfile
from academics.models import Event, StudentFeePayment
from assessments.models import Result
from attendance.models import Attendance, AttendanceSummary


@login_required
def parent_dashboard(request):
    """Parent dashboard view"""
    # Get parent profile
    try:
        parent_profile = request.user.parent_profile
    except ParentProfile.DoesNotExist:
        parent_profile = None
    
    # Get children (students)
    children = []
    if parent_profile:
        children = parent_profile.children.all()
    
    # Get child details
    child_data = []
    for child in children:
        # Get recent results
        recent_results = Result.objects.filter(student=child).order_by('-recorded_at')[:5]
        
        # Get attendance summary
        import datetime
        today = datetime.date.today()
        current_month = today.month
        current_year = today.year
        attendance_summary = AttendanceSummary.objects.filter(
            student=child,
            month=current_month,
            year=current_year
        ).first()
        
        # Get fee status
        fee_payments = StudentFeePayment.objects.filter(student=child)[:3]
        
        child_data.append({
            'profile': child,
            'recent_results': recent_results,
            'attendance_summary': attendance_summary,
            'fee_payments': fee_payments,
        })
    
    # Get upcoming events
    events = Event.objects.all().order_by('start_date')[:5]
    
    context = {
        'parent_profile': parent_profile,
        'children': children,
        'child_data': child_data,
        'events': events,
    }
    return render(request, 'parent/dashboard.html', context)


@login_required
def parent_child_results(request, child_id):
    """Parent view child's results"""
    child = get_object_or_404(StudentProfile, id=child_id)
    
    # Verify parent has access to this child
    try:
        parent_profile = request.user.parent_profile
        if child not in parent_profile.children.all():
            return render(request, '403.html', {'message': 'You do not have access to this student\'s records.'})
    except ParentProfile.DoesNotExist:
        return render(request, '403.html', {'message': 'You do not have access to this student\'s records.'})
    
    results = Result.objects.filter(student=child).order_by('-recorded_at')
    
    return render(request, 'parent/child_results.html', {'child': child, 'results': results})


@login_required
def parent_child_attendance(request, child_id):
    """Parent view child's attendance"""
    child = get_object_or_404(StudentProfile, id=child_id)
    
    # Verify parent has access to this child
    try:
        parent_profile = request.user.parent_profile
        if child not in parent_profile.children.all():
            return render(request, '403.html', {'message': 'You do not have access to this student\'s records.'})
    except ParentProfile.DoesNotExist:
        return render(request, '403.html', {'message': 'You do not have access to this student\'s records.'})
    
    attendances = Attendance.objects.filter(student=child).order_by('-date')[:30]
    summaries = AttendanceSummary.objects.filter(student=child).order_by('-year', '-month')
    
    return render(request, 'parent/child_attendance.html', {
        'child': child,
        'attendances': attendances,
        'summaries': summaries
    })


@login_required
def parent_events(request):
    """Parent events view"""
    events = Event.objects.all().order_by('-start_date')
    return render(request, 'parent/events.html', {'events': events})
