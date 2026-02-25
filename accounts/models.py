from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """Custom user model with role-based authentication"""
    
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('parent', 'Parent'),
        ('faculty', 'Faculty'),
        ('principal', 'Principal'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    date_joined = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    
    # For faculty - assigned subjects
    subjects = models.ManyToManyField('academics.Subject', blank=True, related_name='teachers')
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    @property
    def get_role(self):
        return self.role
    
    @property
    def assigned_subjects(self):
        """Get assigned subjects for faculty"""
        if self.role == 'faculty':
            return self.subjects.all()
        return []
    
    @property
    def assigned_classes(self):
        """Get assigned class sections for faculty"""
        from academics.models import ClassSection
        if self.role == 'faculty':
            return ClassSection.objects.filter(subjects__in=self.subjects.all()).distinct()
        return []


class Stream(models.Model):
    """MPC/BIPC Stream model for Intermediate College"""
    STREAM_CHOICES = [
        ('mpc', 'MPC (Mathematics, Physics, Chemistry)'),
        ('bipc', 'BIPC (Biology, Physics, Chemistry)'),
    ]
    
    name = models.CharField(max_length=20, unique=True, choices=STREAM_CHOICES)
    code = models.CharField(max_length=10, unique=True)  # MPC or BIPC
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.get_name_display()


class StudentProfile(models.Model):
    """Additional student-specific information"""
    COACHING_CHOICES = [
        ('none', 'None'),
        ('jee', 'JEE'),
        ('neet', 'NEET'),
    ]
    
    YEAR_CHOICES = [
        ('1st', '1st Year'),
        ('2nd', '2nd Year'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    student_id = models.CharField(max_length=20, unique=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    grade = models.CharField(max_length=20, blank=True)  # Class/Grade (e.g., 11th, 12th)
    section = models.CharField(max_length=10, blank=True)
    stream = models.ForeignKey(Stream, on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    parent = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='children')
    admission_date = models.DateField(null=True, blank=True)
    
    # New fields for enhanced admission
    coaching_type = models.CharField(max_length=20, choices=COACHING_CHOICES, default='none')
    year = models.CharField(max_length=10, choices=YEAR_CHOICES, blank=True)
    is_competitive = models.BooleanField(default=False, help_text="Enrolled in competitive exams (JEE/NEET)")
    
    def __str__(self):
        return f"Student: {self.user.get_full_name() or self.user.username}"
    
    @property
    def stream_name(self):
        if self.stream:
            return self.stream.get_name_display()
        return "No Stream Assigned"
    
    @property
    def section_type(self):
        """Returns 'Competitive' if enrolled in JEE/NEET, 'Inter' otherwise"""
        if self.coaching_type != 'none':
            return "Competitive"
        return "Inter"


class ParentProfile(models.Model):
    """Additional parent-specific information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='parent_profile')
    occupation = models.CharField(max_length=100, blank=True)
    children = models.ManyToManyField(StudentProfile, related_name='parents')
    
    def __str__(self):
        return f"Parent: {self.user.get_full_name() or self.user.username}"


class FacultyProfile(models.Model):
    """Additional faculty-specific information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='faculty_profile')
    employee_id = models.CharField(max_length=20, unique=True, blank=True)
    department = models.CharField(max_length=100, blank=True)
    qualification = models.CharField(max_length=100, blank=True)
    specialization = models.CharField(max_length=100, blank=True)
    date_of_joining = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return f"Faculty: {self.user.get_full_name() or self.user.username}"


class PrincipalProfile(models.Model):
    """Additional principal-specific information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='principal_profile')
    employee_id = models.CharField(max_length=20, unique=True, blank=True)
    qualification = models.CharField(max_length=100, blank=True)
    date_of_joining = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return f"Principal: {self.user.get_full_name() or self.user.username}"
