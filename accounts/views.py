from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .forms import UserRegistrationForm, UserLoginForm
from .models import StudentProfile, Stream


def user_login(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                
                # Redirect based on user role
                if user.role == 'student':
                    return redirect('student_dashboard')
                elif user.role == 'parent':
                    return redirect('parent_dashboard')
                elif user.role == 'faculty':
                    return redirect('faculty_dashboard')
                elif user.role == 'principal':
                    return redirect('principal_dashboard')
                else:
                    return redirect('home')
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = UserLoginForm()
    
    return render(request, 'accounts/login.html', {'form': form})


def user_register(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('home')
    
    # Import models
    from academics.models import Grade
    from accounts.models import Stream
    
    # Get grades and streams for dropdowns
    grades = Grade.objects.all()
    streams = Stream.objects.all()
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Handle student profile with stream and other fields
            if user.role == 'student':
                student_id = request.POST.get('student_id', '')
                grade = request.POST.get('grade', '')
                section = request.POST.get('section', '')
                date_of_birth = request.POST.get('date_of_birth', None)
                stream_name = request.POST.get('stream', '')
                
                # Get or create stream
                stream = None
                if stream_name:
                    stream = Stream.objects.filter(name=stream_name).first()
                
                # Update student profile
                try:
                    student_profile = user.student_profile
                    student_profile.student_id = student_id
                    student_profile.grade = grade
                    student_profile.section = section
                    if date_of_birth:
                        from datetime import datetime
                        try:
                            student_profile.date_of_birth = datetime.strptime(date_of_birth, '%Y-%m-%d').date()
                        except:
                            pass
                    if stream:
                        student_profile.stream = stream
                    student_profile.save()
                except StudentProfile.DoesNotExist:
                    pass
            
            login(request, user)
            messages.success(request, 'Registration successful!')
            
            # Redirect based on user role
            if user.role == 'student':
                return redirect('student_dashboard')
            elif user.role == 'parent':
                return redirect('parent_dashboard')
            elif user.role == 'faculty':
                return redirect('faculty_dashboard')
            elif user.role == 'principal':
                return redirect('principal_dashboard')
            else:
                return redirect('home')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'accounts/register.html', {'form': form, 'grades': grades, 'streams': streams})


@login_required
def user_logout(request):
    """User logout view"""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def home(request):
    """Home view - redirects to appropriate dashboard based on role"""
    if request.user.role == 'student':
        return redirect('student_dashboard')
    elif request.user.role == 'parent':
        return redirect('parent_dashboard')
    elif request.user.role == 'faculty':
        return redirect('faculty_dashboard')
    elif request.user.role == 'principal':
        return redirect('principal_dashboard')
    else:
        return render(request, 'accounts/home.html')


def role_login(request):
    """Role-based login selection page"""
    return render(request, 'accounts/role_login.html')
