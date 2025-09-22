from django.db import models
from django.contrib.auth.models import User
from bookings.models import Booking
from django.core.exceptions import ValidationError
import re

def clean_message_text(text):
    """
    Clean message text by detecting and blocking phone numbers and emails
    """
    # Detect phone numbers
    phone_pattern = r'(\+?\d[\d\s\-\(\)]{6,}\d)'
    phone_matches = re.findall(phone_pattern, text)
    
    # Detect email addresses
    email_pattern = r'[\w\.\-%+]+@[A-Za-z0-9\.\-]+\.[A-Za-z]{2,}'
    email_matches = re.findall(email_pattern, text)
    
    # If phone numbers or emails are detected, block the message
    if phone_matches or email_matches:
        raise ValidationError("Messages containing phone numbers or email addresses are not allowed.")
    
    return text

class ChatRoom(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='chat_room')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"Chat for Booking #{self.booking.id}"
    
    def get_participants(self):
        """Get both participants in the chat"""
        return [self.booking.customer, self.booking.provider.user]
    
    def user_can_access(self, user):
        """Check if user can access this chat room"""
        return user in self.get_participants()

class Message(models.Model):
    MESSAGE_TYPES = (
        ('user', 'User Message'),
        ('system', 'System Message'),
        ('blocked', 'Blocked Message'),
    )
    
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPES, default='user')
    text = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"Message from {self.sender.username} in {self.room}"
    
    def clean(self):
        """Validate message text before saving"""
        if self.message_type == 'user':
            self.text = clean_message_text(self.text)
    
    def save(self, *args, **kwargs):
        # Clean message text before saving
        self.clean()
        super().save(*args, **kwargs)
    
    def mark_as_read(self):
        """Mark message as read"""
        self.is_read = True
        self.save()