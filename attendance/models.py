from django.db import models
from django.utils import timezone


class WorkingDay(models.Model):
    """Track working days - holidays should not reduce attendance percentage"""
    date = models.DateField(unique=True)
    is_working_day = models.BooleanField(default=True)
    reason = models.CharField(max_length=100, blank=True, help_text="e.g., Holiday, Sunday, Exam, etc.")
    
    class Meta:
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.date} - {'Working' if self.is_working_day else self.reason}"


class Attendance(models.Model):
    """Daily attendance model - Once per day in morning"""
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('excused', 'Excused'),
    ]
    
    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='present')
    remarks = models.TextField(blank=True)
    marked_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, limit_choices_to={'role': 'faculty'})
    marked_at = models.DateTimeField(default=timezone.now)
    locked_at = models.DateTimeField(null=True, blank=True, help_text="When attendance was locked for the day")
    
    class Meta:
        unique_together = ['student', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.student} - {self.date} - {self.get_status_display()}"
    
    @property
    def is_present(self):
        """Returns True if student is present"""
        return self.status in ['present', 'late']
    
    @property
    def is_locked(self):
        """Check if attendance is locked (after 6 PM)"""
        if self.locked_at:
            return True
        # Auto-lock after 6 PM today
        from django.utils import timezone
        import datetime
        now = timezone.now()
        today_6pm = now.replace(hour=18, minute=0, second=0, microsecond=0)
        if now > today_6pm and self.date == now.date():
            return True
        return False


class AttendanceSummary(models.Model):
    """Monthly attendance summary"""
    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='attendance_summaries')
    month = models.IntegerField()  # 1-12
    year = models.IntegerField()
    total_days = models.IntegerField(default=0)
    present_days = models.IntegerField(default=0)
    absent_days = models.IntegerField(default=0)
    late_days = models.IntegerField(default=0)
    excused_days = models.IntegerField(default=0)
    attendance_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    class Meta:
        unique_together = ['student', 'month', 'year']
    
    def __str__(self):
        return f"{self.student} - {self.month}/{self.year}"


class ClassAttendance(models.Model):
    """Class-wise attendance for a specific period"""
    class_section = models.ForeignKey('academics.ClassSection', on_delete=models.CASCADE, related_name='attendances')
    subject = models.ForeignKey('academics.Subject', on_delete=models.CASCADE, null=True, blank=True)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    marked_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, limit_choices_to={'role': 'faculty'})
    marked_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        unique_together = ['class_section', 'date', 'start_time']
    
    def __str__(self):
        return f"{self.class_section} - {self.date}"


class ClassAttendanceRecord(models.Model):
    """Individual student attendance in a class"""
    class_attendance = models.ForeignKey(ClassAttendance, on_delete=models.CASCADE, related_name='records')
    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=Attendance.STATUS_CHOICES, default='present')
    remarks = models.TextField(blank=True)
    
    class Meta:
        unique_together = ['class_attendance', 'student']
    
    def __str__(self):
        return f"{self.student} - {self.class_attendance.date}"
