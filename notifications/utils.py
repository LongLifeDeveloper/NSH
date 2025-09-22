from django.contrib.auth.models import User
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import Notification

def send_notification(user, title, message, notification_type='system', link=None, related_id=None):
    """Send a notification to a user"""
    # Create notification in database
    notification = Notification.objects.create(
        user=user,
        title=title,
        message=message,
        notification_type=notification_type,
        link=link,
        related_id=related_id
    )
    
    # Send real-time notification via WebSocket
    channel_layer = get_channel_layer()
    group_name = f'notifications_{user.id}'
    
    # Get unread count
    unread_count = Notification.objects.filter(user=user, is_read=False).count()
    
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            'type': 'send_notification',
            'notification': {
                'id': notification.id,
                'title': title,
                'message': message,
                'type': notification_type,
                'icon': notification.get_icon(),
                'color': notification.get_color(),
                'created_at': notification.created_at.isoformat(),
                'url': notification.get_absolute_url(),
            },
            'unread_count': unread_count
        }
    )
    
    return notification

def send_notification_to_users(users, title, message, notification_type='system', link=None, related_id=None):
    """Send notification to multiple users"""
    notifications = []
    for user in users:
        notifications.append(
            send_notification(user, title, message, notification_type, link, related_id)
        )
    return notifications

def notify_booking_created(booking):
    """Notify provider about new booking"""
    send_notification(
        user=booking.provider.user,
        title="New Booking Request",
        message=f"You have a new booking request from {booking.customer.username} for {booking.service.title}",
        notification_type='booking_request',
        related_id=booking.id
    )

def notify_booking_status_update(booking, old_status, new_status):
    """Notify about booking status change"""
    status_display = dict(booking.STATUS_CHOICES)[new_status]
    
    if new_status == 'accepted':
        send_notification(
            user=booking.customer,
            title="Booking Accepted",
            message=f"Your booking for {booking.service.title} has been accepted by {booking.provider.user.username}",
            notification_type='booking_update',
            related_id=booking.id
        )
    elif new_status == 'rejected':
        send_notification(
            user=booking.customer,
            title="Booking Rejected",
            message=f"Your booking for {booking.service.title} has been rejected by {booking.provider.user.username}",
            notification_type='booking_update',
            related_id=booking.id
        )
    elif new_status == 'completed':
        send_notification(
            user=booking.customer,
            title="Service Completed",
            message=f"Your service {booking.service.title} has been marked as completed by {booking.provider.user.username}",
            notification_type='booking_completed',
            related_id=booking.id
        )
    elif new_status == 'cancelled':
        # Notify both parties about cancellation
        if old_status in ['pending', 'accepted']:
            cancelled_by = booking.customer if booking.customer != booking.provider.user else booking.provider.user
            message = f"Booking for {booking.service.title} has been cancelled by {cancelled_by.username}"
            
            send_notification(
                user=booking.provider.user if cancelled_by == booking.customer else booking.customer,
                title="Booking Cancelled",
                message=message,
                notification_type='booking_update',
                related_id=booking.id
            )

def notify_new_message(booking, message):
    """Notify about new message in chat"""
    participants = [booking.customer, booking.provider.user]
    other_participants = [p for p in participants if p != message.sender]
    
    for user in other_participants:
        send_notification(
            user=user,
            title="New Message",
            message=f"You have a new message in your chat for booking #{booking.id}",
            notification_type='message',
            related_id=booking.id
        )