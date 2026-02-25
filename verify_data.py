import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'lms_project.settings')
django.setup()

from django.contrib.auth import get_user_model
from accounts.models import StudentProfile

User = get_user_model()
u = User.objects.get(username='faculty1')

print('Faculty1 assigned classes:')
for c in u.assigned_classes:
    print(f'  ID: {c.id}, {c.grade.name} - Section {c.section}')

print()
print('Students in faculty classes:')
grades = list(u.assigned_classes.values_list('grade__name', flat=True))
sections = list(u.assigned_classes.values_list('section', flat=True))
students = StudentProfile.objects.filter(grade__in=grades, section__in=sections)
for s in students:
    print(f'  {s.user.username}: {s.grade} - {s.section}')
