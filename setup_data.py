"""
Setup script to create Grades and ClassSections for the LMS
Run with: python manage.py shell < setup_data.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lms_project.settings')
django.setup()

from academics.models import Grade, ClassSection, Subject
from accounts.models import Stream

def setup_grades_and_classes():
    print("Setting up Grades and Class Sections...")
    
    # Create Grades for Intermediate College (Junior College)
    grades_data = [
        {'name': 'Inter 1st Year', 'level': 11},
        {'name': 'Inter 2nd Year', 'level': 12},
    ]
    
    print("\nCreating Grades...")
    for grade_data in grades_data:
        grade, created = Grade.objects.get_or_create(
            level=grade_data['level'],
            defaults={'name': grade_data['name']}
        )
        if created:
            print(f"  Created: {grade.name}")
        else:
            print(f"  Already exists: {grade.name}")
    
    # Get or create MPC stream for intermediate classes
    mpc_stream, _ = Stream.objects.get_or_create(
        name='mpc',
        defaults={'code': 'MPC', 'description': 'Mathematics, Physics, Chemistry'}
    )
    
    # Create ClassSections for Grades 1-10
    print("\nCreating Class Sections...")
    sections = ['A', 'B', 'C']
    academic_year = '2024-2025'
    
    grades = Grade.objects.all()
    for grade in grades:
        for section in sections:
            class_section, created = ClassSection.objects.get_or_create(
                grade=grade,
                section=section,
                academic_year=academic_year,
                defaults={}
            )
            if created:
                print(f"  Created: {grade.name} - Section {section}")
            else:
                print(f"  Already exists: {grade.name} - Section {section}")
    
    # Add some subjects to class sections if they exist
    subjects = Subject.objects.all()[:5]  # Get first 5 subjects
    for class_section in ClassSection.objects.all()[:10]:  # Add to first 10 class sections
        for subject in subjects:
            class_section.subjects.add(subject)
    
    print("\n✅ Setup complete!")
    print(f"Total Grades: {Grade.objects.count()}")
    print(f"Total Class Sections: {ClassSection.objects.count()}")
    print(f"Total Subjects: {Subject.objects.count()}")

if __name__ == '__main__':
    setup_grades_and_classes()
