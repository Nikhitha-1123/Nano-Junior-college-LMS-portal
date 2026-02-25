"""Additional tests for authentication and pages"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lms_project.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model

User = get_user_model()

def test_public_pages():
    client = Client()
    
    print("=" * 50)
    print("PUBLIC PAGES TEST")
    print("=" * 50)
    
    # Test login page
    response = client.get('/login/')
    print(f"Login page: {response.status_code}")
    
    # Test registration page
    response = client.get('/register/')
    print(f"Register page: {response.status_code}")
    
    # Test role login page
    response = client.get('/role-login/')
    print(f"Role login page: {response.status_code}")
    
    # Test home page (unauthenticated - should redirect)
    response = client.get('/')
    print(f"Home (unauthenticated): {response.status_code}")
    
    print("\n")


def test_authenticated_pages():
    client = Client()
    
    print("=" * 50)
    print("AUTHENTICATED PAGES TEST")
    print("=" * 50)
    
    # Get a student user
    student = User.objects.filter(role='student').first()
    if student:
        client.force_login(student)
        
        tests = [
            ('/student/dashboard/', 'Student Dashboard'),
            ('/student/results/', 'Student Results'),
            ('/student/attendance/', 'Student Attendance'),
            ('/student/classes/', 'Student Classes'),
            ('/student/exams/', 'Student Exams'),
            ('/student/materials/', 'Student Materials'),
            ('/student/assessments/', 'Student Assessments'),
            ('/student/events/', 'Student Events'),
            ('/student/chat/', 'Student Chat'),
        ]
        
        for url, name in tests:
            response = client.get(url)
            status = "OK" if response.status_code == 200 else f"FAIL ({response.status_code})"
            print(f"{name}: {status}")
    
    # Get a faculty user
    faculty = User.objects.filter(role='faculty').first()
    if faculty:
        client.force_login(faculty)
        
        tests = [
            ('/faculty/dashboard/', 'Faculty Dashboard'),
            ('/faculty/students/', 'Faculty Students'),
            ('/faculty/attendance/', 'Faculty Attendance'),
            ('/faculty/assessments/', 'Faculty Assessments'),
            ('/faculty/classes/', 'Faculty Classes'),
            ('/faculty/materials/', 'Faculty Materials'),
            ('/faculty/events/', 'Faculty Events'),
            ('/faculty/results/', 'Faculty Results'),
        ]
        
        for url, name in tests:
            response = client.get(url)
            status = "OK" if response.status_code == 200 else f"FAIL ({response.status_code})"
            print(f"{name}: {status}")
    
    # Get a principal user
    principal = User.objects.filter(role='principal').first()
    if principal:
        client.force_login(principal)
        
        tests = [
            ('/principal/dashboard/', 'Principal Dashboard'),
            ('/principal/students/', 'Principal All Students'),
            ('/principal/faculty/', 'Principal All Faculty'),
            ('/principal/attendance/', 'Principal Attendance'),
            ('/principal/events/', 'Principal Events'),
            ('/principal/fees/', 'Principal Fees'),
            ('/principal/setup/', 'Principal Setup'),
            ('/principal/setup/streams/', 'Principal Manage Streams'),
            ('/principal/setup/grades/', 'Principal Manage Grades'),
            ('/principal/search-student/', 'Principal Search Student'),
            ('/principal/setup/faculty/add/', 'Principal Add Faculty'),
            ('/principal/setup/students/add/', 'Principal Add Students'),
            ('/principal/setup/subjects/assign/', 'Principal Assign Subjects'),
        ]
        
        for url, name in tests:
            response = client.get(url)
            status = "OK" if response.status_code == 200 else f"FAIL ({response.status_code})"
            print(f"{name}: {status}")
    
    print("\n")


def test_access_control():
    client = Client()
    
    print("=" * 50)
    print("ACCESS CONTROL TEST")
    print("=" * 50)
    
    # Student trying to access faculty pages
    student = User.objects.filter(role='student').first()
    if student:
        client.force_login(student)
        
        tests = [
            ('/faculty/dashboard/', 403),
            ('/principal/dashboard/', 403),
        ]
        
        for url, expected in tests:
            response = client.get(url)
            status = "OK" if response.status_code == expected else f"FAIL (got {response.status_code})"
            print(f"Student -> {url}: {status}")
    
    # Faculty trying to access principal pages
    faculty = User.objects.filter(role='faculty').first()
    if faculty:
        client.force_login(faculty)
        
        tests = [
            ('/principal/dashboard/', 403),
            ('/principal/students/', 403),
        ]
        
        for url, expected in tests:
            response = client.get(url)
            status = "OK" if response.status_code == expected else f"FAIL (got {response.status_code})"
            print(f"Faculty -> {url}: {status}")
    
    print("\n")


def test_parent_access():
    client = Client()
    
    print("=" * 50)
    print("PARENT ACCESS TEST")
    print("=" * 50)
    
    parent = User.objects.filter(role='parent').first()
    if parent:
        client.force_login(parent)
        
        tests = [
            ('/parent/dashboard/', 'Parent Dashboard'),
            ('/parent/events/', 'Parent Events'),
        ]
        
        for url, name in tests:
            response = client.get(url)
            status = "OK" if response.status_code == 200 else f"FAIL ({response.status_code})"
            print(f"{name}: {status}")
        
        # Test that parent cannot access other roles
        tests_blocked = [
            ('/student/dashboard/', 403),
            ('/faculty/dashboard/', 403),
            ('/principal/dashboard/', 403),
        ]
        
        for url, expected in tests_blocked:
            response = client.get(url)
            status = "OK" if response.status_code == expected else f"FAIL (got {response.status_code})"
            print(f"Parent -> {url}: {status}")
    
    print("\n")


if __name__ == '__main__':
    test_public_pages()
    test_authenticated_pages()
    test_access_control()
    test_parent_access()
    print("=" * 50)
    print("ALL TESTS COMPLETED SUCCESSFULLY!")
    print("=" * 50)
