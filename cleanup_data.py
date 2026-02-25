"""
Script to clean up corrupted data in the LMS
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lms_project.settings')
django.setup()

from accounts.models import StudentProfile, User

# Delete corrupted student record (Nikhitha with section 'Class 1')
corrupted_students = StudentProfile.objects.filter(section='Class 1')
print(f"Found {corrupted_students.count()} corrupted student records")
for s in corrupted_students:
    print(f"Deleting: {s.user.username} - Grade: {s.grade}, Section: {s.section}")
    s.user.delete()  # This will also delete the StudentProfile due to CASCADE

print("\nCleanup complete!")
print(f"Remaining students: {StudentProfile.objects.count()}")
