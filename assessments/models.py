from django.db import models
from django.utils import timezone


class Assessment(models.Model):
    """Assessment/Exam model"""
    ASSESSMENT_TYPES = [
        ('quiz', 'Quiz'),
        ('test', 'Test'),
        ('midterm', 'Midterm'),
        ('final', 'Final Exam'),
        ('assignment', 'Assignment'),
        ('project', 'Project'),
    ]
    
    title = models.CharField(max_length=200)
    assessment_type = models.CharField(max_length=20, choices=ASSESSMENT_TYPES)
    subject = models.ForeignKey('academics.Subject', on_delete=models.CASCADE, related_name='assessments')
    class_section = models.ForeignKey('academics.ClassSection', on_delete=models.CASCADE, related_name='assessments')
    total_marks = models.IntegerField()
    passing_marks = models.IntegerField()
    weightage = models.DecimalField(max_digits=5, decimal_places=2, help_text="Weightage in percentage")
    description = models.TextField(blank=True)
    instructions = models.TextField(blank=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    duration_minutes = models.IntegerField(default=60)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, limit_choices_to={'role': 'faculty'})
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.title} - {self.subject.name}"


class AssessmentQuestion(models.Model):
    """Questions for assessments"""
    QUESTION_TYPES = [
        ('mcq', 'Multiple Choice'),
        ('short', 'Short Answer'),
        ('long', 'Long Answer'),
        ('true_false', 'True/False'),
    ]
    
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default='mcq')
    marks = models.IntegerField()
    options = models.JSONField(blank=True, null=True, help_text="For MCQ: {'A': 'option1', 'B': 'option2', ...}")
    correct_answer = models.TextField(blank=True)
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"Q{self.order}: {self.question_text[:50]}..."


class StudentAssessment(models.Model):
    """Student's assessment submissions"""
    STATUS_CHOICES = [
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('submitted', 'Submitted'),
        ('graded', 'Graded'),
    ]
    
    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='assessments')
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name='student_assessments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started')
    marks_obtained = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    answers = models.JSONField(blank=True, null=True)
    started_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    graded_at = models.DateTimeField(null=True, blank=True)
    graded_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['student', 'assessment']
    
    def __str__(self):
        return f"{self.student} - {self.assessment.title}"


class Result(models.Model):
    """Student results/grades"""
    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='results')
    subject = models.ForeignKey('academics.Subject', on_delete=models.CASCADE, related_name='results')
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, null=True, blank=True)
    marks_obtained = models.DecimalField(max_digits=10, decimal_places=2)
    total_marks = models.IntegerField()
    grade = models.CharField(max_length=5, blank=True)
    percentage = models.DecimalField(max_digits=5, decimal_places=2)
    remarks = models.TextField(blank=True)
    recorded_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True)
    recorded_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['-recorded_at']
    
    def __str__(self):
        return f"{self.student} - {self.subject.name}: {self.marks_obtained}/{self.total_marks}"
