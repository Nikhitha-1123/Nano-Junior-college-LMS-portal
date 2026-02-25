from django.db import models
from django.utils import timezone


class ChatRoom(models.Model):
    """Chat room for student-mentor communication"""
    name = models.CharField(max_length=200)
    student = models.ForeignKey('accounts.StudentProfile', on_delete=models.CASCADE, related_name='chat_rooms')
    mentor = models.ForeignKey('accounts.User', on_delete=models.CASCADE, limit_choices_to={'role': 'faculty'}, related_name='mentor_rooms')
    subject = models.ForeignKey('academics.Subject', on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"Chat: {self.student} - {self.mentor}"


class Message(models.Model):
    """Chat messages"""
    chat_room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    attachment = models.FileField(upload_to='chat_attachments/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"Message by {self.sender} at {self.created_at}"
