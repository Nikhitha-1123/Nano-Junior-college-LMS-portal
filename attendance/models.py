from django.db import models
from django.utils import timezone


class Attendance(models.Model):
    """Daily attendance model"""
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
    marked_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, limit_choices_to={'role': 'faculty'})
    marked_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        unique_together = ['student', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.student} - {self.date} - {self.get_status_display()}"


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
