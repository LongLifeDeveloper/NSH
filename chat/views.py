from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.db import transaction
import json

from .models import ChatRoom, Message
from bookings.models import Booking

@login_required
def chat_room(request, booking_id):
    """Chat room modal view"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check if user has permission to access this chat
    if request.user != booking.customer and request.user != booking.provider.user:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get or create chat room
    chat_room, created = ChatRoom.objects.get_or_create(booking=booking)
    
    # Get messages
    messages = chat_room.messages.all().order_by('created_at')[:50]
    
    context = {
        'chat_room': chat_room,
        'messages': messages,
        'other_user': booking.provider.user if request.user == booking.customer else booking.customer,
        'booking': booking,
    }
    
    return render(request, 'chat/chat_modal.html', context)

@login_required
@require_http_methods(["POST"])
def send_message(request, booking_id):
    """API endpoint to send message (fallback for non-WebSocket clients)"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check if user has permission to access this chat
    if request.user != booking.customer and request.user != booking.provider.user:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get or create chat room
    chat_room, created = ChatRoom.objects.get_or_create(booking=booking)
    
    try:
        message_text = request.POST.get('message', '').strip()
        
        if not message_text:
            return JsonResponse({'error': 'Message cannot be empty'}, status=400)
        
        # Save message
        message = Message.objects.create(
            room=chat_room,
            sender=request.user,
            text=message_text
        )
        
        return JsonResponse({
            'success': True,
            'message_id': message.id,
            'timestamp': message.created_at.isoformat()
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
@require_http_methods(["POST"])
def mark_messages_read(request, booking_id):
    """Mark messages as read"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check if user has permission to access this chat
    if request.user != booking.customer and request.user != booking.provider.user:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        message_ids = json.loads(request.POST.get('message_ids', '[]'))
        
        # Mark messages as read
        Message.objects.filter(
            id__in=message_ids,
            room__booking=booking,
            sender__ne=request.user  # Only mark others' messages as read
        ).update(is_read=True)
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
def get_messages(request, booking_id):
    """Get chat messages (API endpoint)"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check if user has permission to access this chat
    if request.user != booking.customer and request.user != booking.provider.user:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get chat room
    chat_room = get_object_or_404(ChatRoom, booking=booking)
    
    # Get messages
    messages = chat_room.messages.all().order_by('created_at')
    
    # Apply limit if provided
    limit = request.GET.get('limit')
    if limit and limit.isdigit():
        messages = messages[:int(limit)]
    
    messages_data = []
    for message in messages:
        messages_data.append({
            'id': message.id,
            'text': message.text,
            'sender_id': message.sender.id,
            'sender_name': message.sender.username,
            'message_type': message.message_type,
            'is_read': message.is_read,
            'timestamp': message.created_at.isoformat(),
            'is_own': message.sender == request.user
        })
    
    return JsonResponse({'messages': messages_data})