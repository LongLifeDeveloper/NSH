from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('booking_request', 'Booking Request'),
        ('booking_update', 'Booking Update'),
        ('booking_completed', 'Booking Completed'),
        ('message', 'New Message'),
        ('review', 'New Review'),
        ('system', 'System Notification'),
        ('provider_approved', 'Provider Approved'),
        ('provider_rejected', 'Provider Rejected'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, default='system')
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=500, blank=True, null=True)
    related_id = models.IntegerField(blank=True, null=True)  # ID of related object (booking, message, etc.)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"
    
    def mark_as_read(self):
        """Mark notification as read"""
        self.is_read = True
        self.save()
    
    def get_absolute_url(self):
        """Get URL for the notification action"""
        if self.link:
            return self.link
        
        # Generate default links based on notification type
        if self.notification_type == 'booking_request' and self.related_id:
            return reverse('booking_detail', kwargs={'booking_id': self.related_id})
        elif self.notification_type == 'message' and self.related_id:
            return reverse('chat_room', kwargs={'booking_id': self.related_id})
        elif self.notification_type == 'review' and self.related_id:
            return reverse('provider_profile', kwargs={'provider_id': self.related_id})
        
        return reverse('notification_list')
    
    def get_icon(self):
        """Get Lucide icon based on notification type"""
        icons = {
            'booking_request': 'calendar',
            'booking_update': 'refresh-cw',
            'booking_completed': 'check-circle',
            'message': 'message-square',
            'review': 'star',
            'system': 'bell',
            'provider_approved': 'user-check',
            'provider_rejected': 'user-x',
        }
        return icons.get(self.notification_type, 'bell')
    
    def get_color(self):
        """Get color class based on notification type"""
        colors = {
            'booking_request': 'text-blue-600 bg-blue-50',
            'booking_update': 'text-blue-600 bg-blue-50',
            'booking_completed': 'text-emerald-600 bg-emerald-50',
            'message': 'text-purple-600 bg-purple-50',
            'review': 'text-yellow-600 bg-yellow-50',
            'system': 'text-gray-600 bg-gray-50',
            'provider_approved': 'text-emerald-600 bg-emerald-50',
            'provider_rejected': 'text-red-600 bg-red-50',
        }
        return colors.get(self.notification_type, 'text-gray-600 bg-gray-50')