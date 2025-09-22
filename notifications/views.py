from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta

from .models import Notification

@login_required
def notification_list(request):
    """Notification center modal view"""
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:50]
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    
    context = {
        'notifications': notifications,
        'unread_count': unread_count,
    }
    
    return render(request, 'notifications/notification_modal.html', context)

@login_required
@require_http_methods(["GET"])
def get_notifications(request):
    """API endpoint to get notifications (for real-time updates)"""
    limit = int(request.GET.get('limit', 20))
    unread_only = request.GET.get('unread_only', 'false').lower() == 'true'
    
    notifications = Notification.objects.filter(user=request.user)
    
    if unread_only:
        notifications = notifications.filter(is_read=False)
    
    notifications = notifications.order_by('-created_at')[:limit]
    
    notifications_data = []
    for notification in notifications:
        notifications_data.append({
            'id': notification.id,
            'title': notification.title,
            'message': notification.message,
            'type': notification.notification_type,
            'is_read': notification.is_read,
            'icon': notification.get_icon(),
            'color': notification.get_color(),
            'created_at': notification.created_at.isoformat(),
            'time_ago': timesince(notification.created_at),
            'url': notification.get_absolute_url(),
        })
    
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    
    return JsonResponse({
        'notifications': notifications_data,
        'unread_count': unread_count,
    })

@login_required
@require_http_methods(["POST"])
def mark_as_read(request, notification_id=None):
    """Mark notification(s) as read"""
    if notification_id:
        # Mark single notification as read
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)
        notification.mark_as_read()
        return JsonResponse({'success': True})
    else:
        # Mark all notifications as read
        notifications = Notification.objects.filter(user=request.user, is_read=False)
        notifications.update(is_read=True)
        return JsonResponse({'success': True, 'marked_read': notifications.count()})

@login_required
@require_http_methods(["DELETE"])
def delete_notification(request, notification_id):
    """Delete a notification"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.delete()
    return JsonResponse({'success': True})

@login_required
@require_http_methods(["DELETE"])
def clear_all(request):
    """Clear all notifications"""
    notifications = Notification.objects.filter(user=request.user)
    count = notifications.count()
    notifications.delete()
    return JsonResponse({'success': True, 'deleted_count': count})

# Helper function for time since
def timesince(dt):
    """Human-readable time since"""
    now = timezone.now()
    diff = now - dt
    
    if diff < timedelta(minutes=1):
        return 'just now'
    elif diff < timedelta(hours=1):
        minutes = int(diff.total_seconds() / 60)
        return f'{minutes}m ago'
    elif diff < timedelta(days=1):
        hours = int(diff.total_seconds() / 3600)
        return f'{hours}h ago'
    elif diff < timedelta(days=30):
        days = diff.days
        return f'{days}d ago'
    else:
        return dt.strftime('%b %d, %Y')