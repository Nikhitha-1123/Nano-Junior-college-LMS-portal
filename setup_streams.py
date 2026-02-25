"""
Setup script to create MPC and BIPC streams with default subjects
for the Intermediate College LMS
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lms_project.settings')
django.setup()

from accounts.models import Stream
from academics.models import Subject

def setup_streams_and_subjects():
    print("Setting up MPC and BIPC streams...")
    
    # Create MPC Stream
    mpc_stream, created = Stream.objects.get_or_create(
        name='mpc',
        defaults={
            'code': 'MPC',
            'description': 'Mathematics, Physics, Chemistry - For engineering and technical careers'
        }
    )
    if created:
        print("Created MPC stream")
    else:
        print("MPC stream already exists")
    
    # Create BIPC Stream
    bipc_stream, created = Stream.objects.get_or_create(
        name='bipc',
        defaults={
            'code': 'BIPC',
            'description': 'Biology, Physics, Chemistry - For medical and life sciences careers'
        }
    )
    if created:
        print("Created BIPC stream")
    else:
        print("BIPC stream already exists")
    
    # Create MPC Subjects
    mpc_subjects = [
        {'name': 'Mathematics', 'code': 'MATH', 'description': 'Advanced Mathematics including Calculus, Algebra, and Statistics'},
        {'name': 'Physics', 'code': 'PHY', 'description': 'Physics including Mechanics, Thermodynamics, and Electromagnetism'},
        {'name': 'Chemistry', 'code': 'CHEM', 'description': 'Chemistry including Organic, Inorganic, and Physical Chemistry'},
        {'name': 'English', 'code': 'ENG', 'description': 'English Language and Literature'},
        {'name': 'Telugu/Hindi', 'code': 'LANG', 'description': 'Second Language'},
    ]
    
    print("\nCreating MPC subjects...")
    for subj in mpc_subjects:
        subject, created = Subject.objects.get_or_create(
            code=subj['code'],
            defaults={
                'name': subj['name'],
                'description': subj['description'],
                'stream': mpc_stream
            }
        )
        if created:
            print(f"  Created: {subj['name']} ({subj['code']})")
        else:
            print(f"  Already exists: {subj['name']} ({subj['code']})")
    
    # Create BIPC Subjects
    bipc_subjects = [
        {'name': 'Biology', 'code': 'BIO', 'description': 'Biology including Botany and Zoology'},
        {'name': 'Physics', 'code': 'PHY', 'description': 'Physics including Mechanics, Thermodynamics, and Electromagnetism'},
        {'name': 'Chemistry', 'code': 'CHEM', 'description': 'Chemistry including Organic, Inorganic, and Physical Chemistry'},
        {'name': 'English', 'code': 'ENG', 'description': 'English Language and Literature'},
        {'name': 'Telugu/Hindi', 'code': 'LANG', 'description': 'Second Language'},
    ]
    
    print("\nCreating BIPC subjects...")
    for subj in bipc_subjects:
        subject, created = Subject.objects.get_or_create(
            code=subj['code'],
            defaults={
                'name': subj['name'],
                'description': subj['description'],
                'stream': bipc_stream
            }
        )
        if created:
            print(f"  Created: {subj['name']} ({subj['code']})")
        else:
            print(f"  Already exists: {subj['name']} ({subj['code']})")
    
    print("\n✅ Setup complete!")
    print(f"Total Streams: {Stream.objects.count()}")
    print(f"Total Subjects: {Subject.objects.count()}")

if __name__ == '__main__':
    setup_streams_and_subjects()
