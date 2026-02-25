"""
Script to create test users for the LMS Portal
Run with: python manage.py shell < create_test_users.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lms_project.settings')
django.setup()

from django.contrib.auth import get_user_model
from accounts.models import StudentProfile, ParentProfile, FacultyProfile, PrincipalProfile
from academics.models import Grade, ClassSection, Subject

User = get_user_model()

# Create test users
def create_users():
    # First ensure we have subjects and classes
    ensure_subjects_and_classes()
    
    # Student
    if not User.objects.filter(username='student1').exists():
        student_user = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='student123',
            role='student',
            first_name='John',
            last_name='Student'
        )
        # Get a class section
        class_section = ClassSection.objects.first()
        grade = class_section.grade.name if class_section else 'Inter 1st Year'
        section = class_section.section if class_section else 'A'
        
        StudentProfile.objects.create(
            user=student_user, 
            student_id='STU001',
            grade=grade,
            section=section
        )
        print("Created student: student1 / student123")
    
    # Create more students for testing
    student_names = [
        ('Alice', 'Brown', 'STU002'),
        ('Bob', 'Wilson', 'STU003'),
        ('Charlie', 'Davis', 'STU004'),
        ('Diana', 'Miller', 'STU005'),
        ('Eve', 'Taylor', 'STU006'),
    ]
    
    class_sections = list(ClassSection.objects.all())
    for i, (first_name, last_name, student_id) in enumerate(student_names):
        username = f'student{i+2}'
        if not User.objects.filter(username=username).exists():
            student_user = User.objects.create_user(
                username=username,
                email=f'student{i+2}@test.com',
                password='student123',
                role='student',
                first_name=first_name,
                last_name=last_name
            )
            # Assign to different class sections
            class_section = class_sections[i % len(class_sections)] if class_sections else None
            grade = class_section.grade.name if class_section else 'Inter 1st Year'
            section = class_section.section if class_section else 'A'
            
            StudentProfile.objects.create(
                user=student_user,
                student_id=student_id,
                grade=grade,
                section=section
            )
            print(f"Created student: {username} / student123")
    
    # Parent
    if not User.objects.filter(username='parent1').exists():
        parent_user = User.objects.create_user(
            username='parent1',
            email='parent@test.com',
            password='parent123',
            role='parent',
            first_name='Jane',
            last_name='Parent'
        )
        parent_profile = ParentProfile.objects.create(user=parent_user)
        # Link to student1
        student = StudentProfile.objects.filter(user__username='student1').first()
        if student:
            parent_profile.children.add(student)
        print("Created parent: parent1 / parent123")
    
    # Faculty - Assign subjects
    if not User.objects.filter(username='faculty1').exists():
        faculty_user = User.objects.create_user(
            username='faculty1',
            email='faculty@test.com',
            password='faculty123',
            role='faculty',
            first_name='Mr.',
            last_name='Teacher'
        )
        FacultyProfile.objects.create(user=faculty_user, employee_id='FAC001')
        
        # Assign subjects to faculty - get first 3 subjects
        subjects = Subject.objects.all()[:3]
        for subject in subjects:
            faculty_user.subjects.add(subject)
        
        print("Created faculty: faculty1 / faculty123")
        print(f"  Assigned {len(subjects)} subjects to faculty")
    
    # Create additional faculty members
    faculty_data = [
        ('faculty2', 'faculty@test.com', 'Mrs.', 'Science Teacher', 'FAC002'),
        ('faculty3', 'faculty3@test.com', 'Dr.', 'Math Teacher', 'FAC003'),
    ]
    
    for username, email, first_name, last_name, emp_id in faculty_data:
        if not User.objects.filter(username=username).exists():
            faculty_user = User.objects.create_user(
                username=username,
                email=email,
                password='faculty123',
                role='faculty',
                first_name=first_name,
                last_name=last_name
            )
            FacultyProfile.objects.create(user=faculty_user, employee_id=emp_id)
            
            # Assign different subjects to each faculty
            all_subjects = list(Subject.objects.all())
            start_idx = faculty_data.index((username, email, first_name, last_name, emp_id)) * 2
            assigned_subjects = all_subjects[start_idx:start_idx+2]
            for subject in assigned_subjects:
                faculty_user.subjects.add(subject)
            
            print(f"Created faculty: {username} / faculty123")
            print(f"  Assigned {len(assigned_subjects)} subjects to faculty")
    
    # Principal
    if not User.objects.filter(username='principal1').exists():
        principal_user = User.objects.create_user(
            username='principal1',
            email='principal@test.com',
            password='principal123',
            role='principal',
            first_name='Dr.',
            last_name='Principal'
        )
        PrincipalProfile.objects.create(user=principal_user)
        print("Created principal: principal1 / principal123")
    
    print("\n" + "="*50)
    print("All test users created successfully!")
    print("="*50)
    print("\nLogin credentials:")
    print("- Student: student1 / student123")
    print("- Parent: parent1 / parent123")
    print("- Faculty: faculty1 / faculty123")
    print("- Principal: principal1 / principal123")
    
    print("\n" + "="*50)
    print("Database Summary:")
    print("="*50)
    print(f"Total Users: {User.objects.count()}")
    print(f"Total Students: {StudentProfile.objects.count()}")
    print(f"Total Faculty: {FacultyProfile.objects.count()}")
    print(f"Total Grades: {Grade.objects.count()}")
    print(f"Total Class Sections: {ClassSection.objects.count()}")
    print(f"Total Subjects: {Subject.objects.count()}")


def ensure_subjects_and_classes():
    """Ensure we have subjects and classes in the database"""
    from accounts.models import Stream
    
    # Create streams if they don't exist
    mpc_stream, _ = Stream.objects.get_or_create(
        name='mpc',
        defaults={'code': 'MPC', 'description': 'Mathematics, Physics, Chemistry'}
    )
    bipc_stream, _ = Stream.objects.get_or_create(
        name='bipc',
        defaults={'code': 'BIPC', 'description': 'Biology, Physics, Chemistry'}
    )
    
    # Create grades if they don't exist
    grades_data = [
        {'name': 'Inter 1st Year', 'level': 11},
        {'name': 'Inter 2nd Year', 'level': 12},
    ]
    
    for grade_data in grades_data:
        Grade.objects.get_or_create(
            level=grade_data['level'],
            defaults={'name': grade_data['name']}
        )
    
    # Create subjects if they don't exist
    mpc_subjects = [
        {'name': 'Mathematics', 'code': 'MATH'},
        {'name': 'Physics', 'code': 'PHY'},
        {'name': 'Chemistry', 'code': 'CHEM'},
        {'name': 'English', 'code': 'ENG'},
    ]
    
    bipc_subjects = [
        {'name': 'Biology', 'code': 'BIO'},
        {'name': 'Physics', 'code': 'PHY'},
        {'name': 'Chemistry', 'code': 'CHEM'},
        {'name': 'English', 'code': 'ENG'},
    ]
    
    for subj in mpc_subjects:
        Subject.objects.get_or_create(
            code=subj['code'],
            defaults={'name': subj['name'], 'stream': mpc_stream}
        )
    
    for subj in bipc_subjects:
        Subject.objects.get_or_create(
            code=subj['code'],
            defaults={'name': subj['name'], 'stream': bipc_stream}
        )
    
    # Create class sections if they don't exist
    academic_year = '2024-2025'
    sections = ['A', 'B']
    
    for grade in Grade.objects.all():
        for section in sections:
            class_section, created = ClassSection.objects.get_or_create(
                grade=grade,
                section=section,
                academic_year=academic_year,
                defaults={}
            )
            # Add subjects to class section
            all_subjects = Subject.objects.all()
            for subject in all_subjects:
                class_section.subjects.add(subject)
    
    print("Subjects and classes are ready!")


if __name__ == '__main__':
    create_users()
