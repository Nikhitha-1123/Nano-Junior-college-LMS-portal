from django.db import models
from django.utils import timezone


class StudyMaterial(models.Model):
    """Study materials uploaded by faculty"""
    MATERIAL_TYPES = [
        ('pdf', 'PDF'),
        ('doc', 'Document'),
        ('video', 'Video'),
        ('image', 'Image'),
        ('link', 'External Link'),
        ('other', 'Other'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    material_type = models.CharField(max_length=20, choices=MATERIAL_TYPES)
    file = models.FileField(upload_to='materials/', blank=True, null=True)
    external_link = models.URLField(blank=True)
    subject = models.ForeignKey('academics.Subject', on_delete=models.CASCADE, related_name='materials')
    class_section = models.ForeignKey('academics.ClassSection', on_delete=models.CASCADE, related_name='materials')
    uploaded_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, limit_choices_to={'role': 'faculty'})
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.subject.name}"


class MaterialCategory(models.Model):
    """Categories for organizing materials"""
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
