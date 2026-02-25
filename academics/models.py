from django.db import models
from django.utils import timezone


class Grade(models.Model):
    """Grade/Class model (e.g., 1st Grade, 2nd Grade, etc.)"""
    name = models.CharField(max_length=50, unique=True)  # e.g., "1st Grade", "10th Grade"
    level = models.IntegerField(unique=True)  # e.g., 1, 2, 3...10
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['level']
    
    def __str__(self):
        return self.name


class Subject(models.Model):
    """Subject model with stream association for MPC/BIPC"""
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)  # e.g., "MATH", "PHY", "CHEM", "BIO"
    description = models.TextField(blank=True)
    # Stream-specific subjects for Intermediate College
    stream = models.ForeignKey('accounts.Stream', on_delete=models.SET_NULL, null=True, blank=True, related_name='subjects')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        stream_info = f" ({self.stream.code})" if self.stream else ""
        return f"{self.name} ({self.code}){stream_info}"


class ClassSection(models.Model):
    """Class/Section model (e.g., Grade 10 - Section A)"""
    grade = models.ForeignKey(Grade, on_delete=models.CASCADE, related_name='sections')
    section = models.CharField(max_length=10)  # e.g., "A", "B", "C"
    subjects = models.ManyToManyField(Subject, related_name='class_sections')
    academic_year = models.CharField(max_length=20)  # e.g., "2024-2025"
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['grade', 'section', 'academic_year']
        ordering = ['grade__level', 'section']
    
    def __str__(self):
        return f"{self.grade.name} - Section {self.section}"


class Event(models.Model):
    """School events model"""
    EVENT_TYPES = [
        ('exam', 'Exam'),
        ('holiday', 'Holiday'),
        ('activity', 'Activity'),
        ('meeting', 'Meeting'),
        ('other', 'Other'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, default='other')
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    for_grades = models.ManyToManyField(Grade, blank=True, related_name='events')
    image = models.ImageField(upload_to='event_images/', blank=True, null=True, help_text="Upload an image for the event")
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.title} ({self.start_date})"
    
    @property
    def is_upcoming(self):
        """Check if the event is upcoming"""
        from django.utils import timezone
        return self.start_date >= timezone.now()


class ClassSchedule(models.Model):
    """Class schedule/timetable model"""
    DAY_CHOICES = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
    ]
    
    class_section = models.ForeignKey(ClassSection, on_delete=models.CASCADE, related_name='schedules')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    day = models.CharField(max_length=20, choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.CharField(max_length=50, blank=True)
    teacher = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, limit_choices_to={'role': 'faculty'})
    
    class Meta:
        unique_together = ['class_section', 'day', 'start_time']
        ordering = ['day', 'start_time']
    
    def __str__(self):
        return f"{self.class_section} - {self.subject} - {self.get_day_display()}"


class FeeStructure(models.Model):
    """Fee structure for each grade/class"""
    grade = models.ForeignKey(Grade, on_delete=models.CASCADE, related_name='fee_structures')
    academic_year = models.CharField(max_length=20)
    tuition_fee = models.DecimalField(max_digits=10, decimal_places=2)
    exam_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    transport_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    library_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_fee = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['grade', 'academic_year']
    
    def __str__(self):
        return f"{self.grade.name} - {self.academic_year}"


class StudentFeePayment(models.Model):
    """Student fee payment records"""
    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('partial', 'Partial'),
        ('overdue', 'Overdue'),
    ]
    
    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='fee_payments')
    fee_structure = models.ForeignKey(FeeStructure, on_delete=models.CASCADE)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_date = models.DateField(null=True, blank=True)
    payment_mode = models.CharField(max_length=50, blank=True)  # cash, card, online
    transaction_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.student} - {self.fee_structure.academic_year}"
