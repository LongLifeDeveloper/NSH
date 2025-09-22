from django.db.models.signals import post_save
from django.dispatch import receiver
from bookings.models import Booking
from django.utils import timezone
from datetime import timedelta

@receiver(post_save, sender=Booking)
def trigger_review_after_completion(sender, instance, **kwargs):
    """Trigger review modal after booking completion"""
    if instance.tracker.has_changed('status') and instance.status == 'completed':
        # Store in session to trigger review modal on next page load
        # This would be handled by the frontend in a real implementation
        pass