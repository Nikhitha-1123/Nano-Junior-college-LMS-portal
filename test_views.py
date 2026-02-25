"""
Test script to verify all LMS views work correctly - Extended version
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lms_project.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.test import Client
from accounts.models import User

def test_all_views():
    """Test all main views"""
    client = Client()
    errors = []
    
    print("=" * 60)
    print("LMS COMPREHENSIVE VIEW TESTING")
    print("=" * 60)
    
    # Get test users
    users = User.objects.all()
    if not users.exists():
        print("\nNo users found. Please run create_test_users.py first")
        return False
    
    print(f"\nFound {users.count()} users in database")
    
    # ===== STUDENT TESTS =====
    student_user = users.filter(role='student').first()
    if student_user:
        print(f"\n{'='*40}")
        print("STUDENT TESTS")
        print(f"{'='*40}")
        client.force_login(student_user)
        
        student_tests = [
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
        
        for url, name in student_tests:
            response = client.get(url)
            if response.status_code == 200:
                print(f"   ✓ {name}: Status 200")
            else:
                errors.append(f"{name} failed: {response.status_code}")
                print(f"   ✗ {name}: Status {response.status_code}")
    
    # ===== FACULTY TESTS =====
    faculty_user = users.filter(role='faculty').first()
    if faculty_user:
        print(f"\n{'='*40}")
        print("FACULTY TESTS")
        print(f"{'='*40}")
        client.force_login(faculty_user)
        
        faculty_tests = [
            ('/faculty/dashboard/', 'Faculty Dashboard'),
            ('/faculty/students/', 'Faculty Students'),
            ('/faculty/attendance/', 'Faculty Attendance'),
            ('/faculty/assessments/', 'Faculty Assessments'),
            ('/faculty/classes/', 'Faculty Classes'),
            ('/faculty/materials/', 'Faculty Materials'),
            ('/faculty/events/', 'Faculty Events'),
            ('/faculty/results/', 'Faculty Results'),
        ]
        
        for url, name in faculty_tests:
            response = client.get(url)
            if response.status_code == 200:
                print(f"   ✓ {name}: Status 200")
            else:
                errors.append(f"{name} failed: {response.status_code}")
                print(f"   ✗ {name}: Status {response.status_code}")
    
    # ===== PARENT TESTS =====
    parent_user = users.filter(role='parent').first()
    if parent_user:
        print(f"\n{'='*40}")
        print("PARENT TESTS")
        print(f"{'='*40}")
        client.force_login(parent_user)
        
        parent_tests = [
            ('/parent/dashboard/', 'Parent Dashboard'),
            ('/parent/events/', 'Parent Events'),
        ]
        
        for url, name in parent_tests:
            response = client.get(url)
            if response.status_code == 200:
                print(f"   ✓ {name}: Status 200")
            else:
                errors.append(f"{name} failed: {response.status_code}")
                print(f"   ✗ {name}: Status {response.status_code}")
    
    # ===== PRINCIPAL TESTS =====
    principal_user = users.filter(role='principal').first()
    if principal_user:
        print(f"\n{'='*40}")
        print("PRINCIPAL TESTS")
        print(f"{'='*40}")
        client.force_login(principal_user)
        
        principal_tests = [
            ('/principal/dashboard/', 'Principal Dashboard'),
            ('/principal/students/', 'Principal All Students'),
            ('/principal/faculty/', 'Principal All Faculty'),
            ('/principal/attendance/', 'Principal Attendance'),
            ('/principal/events/', 'Principal Events'),
            ('/principal/fees/', 'Principal Fees'),
            ('/principal/setup/', 'Principal Setup'),
            ('/principal/setup/streams/', 'Principal Manage Streams'),
            ('/principal/setup/grades/', 'Principal Manage Grades'),
            ('/principal/search-student/', 'Principal Student Search'),
        ]
        
        for url, name in principal_tests:
            response = client.get(url)
            if response.status_code == 200:
                print(f"   ✓ {name}: Status 200")
            else:
                errors.append(f"{name} failed: {response.status_code}")
                print(f"   ✗ {name}: Status {response.status_code}")
    
    # ===== ACCESS CONTROL TESTS =====
    print(f"\n{'='*40}")
    print("ACCESS CONTROL TESTS")
    print(f"{'='*40}")
    
    # Test student accessing faculty page
    if student_user:
        client.force_login(student_user)
        response = client.get('/faculty/dashboard/')
        if response.status_code == 403:
            print(f"   ✓ Student blocked from Faculty Dashboard: 403")
        else:
            errors.append(f"Student should be blocked from Faculty Dashboard: {response.status_code}")
            print(f"   ✗ Student accessing Faculty Dashboard: {response.status_code}")
    
    # Test faculty accessing principal page
    if faculty_user:
        client.force_login(faculty_user)
        response = client.get('/principal/dashboard/')
        if response.status_code == 403:
            print(f"   ✓ Faculty blocked from Principal Dashboard: 403")
        else:
            errors.append(f"Faculty should be blocked from Principal Dashboard: {response.status_code}")
            print(f"   ✗ Faculty accessing Principal Dashboard: {response.status_code}")
    
    # Summary
    print(f"\n{'='*60}")
    print("TEST SUMMARY")
    print(f"{'='*60}")
    
    if errors:
        print(f"\n✗ Found {len(errors)} errors:")
        for error in errors:
            print(f"  - {error}")
        return False
    else:
        print("\n✓ All comprehensive view tests passed!")
        return True

if __name__ == '__main__':
    success = test_all_views()
    sys.exit(0 if success else 1)
