from django.db.models.signals import post_save
from django.dispatch import receiver
from bookings.models import Booking
from chat.models import Message
from .utils import notify_booking_created, notify_booking_status_update, notify_new_message

@receiver(post_save, sender=Booking)
def handle_booking_created(sender, instance, created, **kwargs):
    """Handle new booking creation"""
    if created:
        notify_booking_created(instance)

@receiver(post_save, sender=Booking)
def handle_booking_status_change(sender, instance, **kwargs):
    """Handle booking status changes"""
    if instance.tracker.has_changed('status'):
        old_status = instance.tracker.previous('status')
        notify_booking_status_update(instance, old_status, instance.status)

@receiver(post_save, sender=Message)
def handle_new_message(sender, instance, created, **kwargs):
    """Handle new messages"""
    if created and instance.message_type == 'user':
        notify_new_message(instance.room.booking, instance)