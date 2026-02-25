"""
Custom decorators for role-based access control
"""
from functools import wraps
from django.shortcuts import render
from django.contrib.auth.decorators import login_required


def role_required(allowed_roles):
    """
    Decorator to restrict access to specific user roles
    Usage: @role_required(['student', 'faculty', 'principal'])
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return view_func(request, *args, **kwargs)
            
            if request.user.role not in allowed_roles:
                return render(request, '403.html', {
                    'message': f'Access denied. This page is only accessible to {", ".join(allowed_roles)} users.'
                }, status=403)
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def student_required(view_func):
    """Decorator to restrict access to students only"""
    return role_required(['student'])(view_func)


def faculty_required(view_func):
    """Decorator to restrict access to faculty only"""
    return role_required(['faculty'])(view_func)


def parent_required(view_func):
    """Decorator to restrict access to parents only"""
    return role_required(['parent'])(view_func)


def principal_required(view_func):
    """Decorator to restrict access to principal only"""
    return role_required(['principal'])(view_func)
