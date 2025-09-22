from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db import transaction
import json
import math
from decimal import Decimal

from .models import Booking
from .forms import BookingForm
from services.models import Service
from notifications.models import Notification

@login_required
def create_booking(request, service_id):
    """Create booking modal view"""
    service = get_object_or_404(Service, id=service_id, is_active=True)
    
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    booking = form.save(commit=False)
                    booking.customer = request.user
                    booking.provider = service.provider
                    booking.service = service
                    booking.base_price = service.price
                    
                    # Calculate distance fee (simplified calculation)
                    # In production, you would use Google Maps Distance Matrix API
                    distance_km = calculate_simple_distance(
                        form.cleaned_data.get('lat'), 
                        form.cleaned_data.get('lng')
                    )
                    booking.distance_km = distance_km
                    booking.distance_fee = booking.calculate_distance_fee(distance_km)
                    booking.total_amount = booking.base_price + booking.distance_fee
                    
                    booking.save()
                    
                    # Create notification for provider
                    Notification.objects.create(
                        user=booking.provider.user,
                        title="New Booking Request",
                        message=f"You have a new booking request from {booking.customer.username} for {booking.service.title}",
                        notification_type="booking_request",
                        related_id=booking.id
                    )
                    
                    return JsonResponse({
                        'success': True,
                        'booking_id': booking.id,
                        'message': 'Booking created successfully!'
                    })
                    
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': str(e)
                })
        
        else:
            errors = {field: error.get_json_data() for field, error in form.errors.items()}
            return JsonResponse({
                'success': False,
                'errors': errors
            })
    
    else:
        form = BookingForm()
        
        # Calculate estimated distance and pricing
        estimated_distance = 5.0  # Default 5km for demo
        estimated_distance_fee = Decimal(estimated_distance) * Decimal('50.00')
        total_amount = service.price + estimated_distance_fee
        commission = total_amount * Decimal('0.05')
        
        context = {
            'service': service,
            'form': form,
            'estimated_distance': estimated_distance,
            'estimated_distance_fee': estimated_distance_fee,
            'total_amount': total_amount,
            'commission': commission,
            'provider_amount': total_amount - commission,
        }
        
        return render(request, 'bookings/booking_modal.html', context)

@login_required
def booking_detail(request, booking_id):
    """Booking detail modal view"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check if user has permission to view this booking
    if booking.customer != request.user and booking.provider.user != request.user:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    return render(request, 'bookings/booking_detail_modal.html', {'booking': booking})

@login_required
def booking_success(request, booking_id):
    """Booking success modal view"""
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    return render(request, 'bookings/booking_success_modal.html', {'booking': booking})

@login_required
@require_http_methods(["POST"])
def update_booking_status(request, booking_id):
    """Update booking status (accept/reject/complete/cancel)"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check permissions
    if request.user != booking.provider.user and request.user != booking.customer:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    new_status = request.POST.get('status')
    
    if new_status not in dict(Booking.STATUS_CHOICES):
        return JsonResponse({'error': 'Invalid status'}, status=400)
    
    # Validate status transitions
    valid_transitions = {
        'pending': ['accepted', 'rejected', 'cancelled'],
        'accepted': ['in_progress', 'cancelled'],
        'in_progress': ['completed', 'cancelled'],
        'completed': [],
        'cancelled': [],
        'rejected': [],
    }
    
    if new_status not in valid_transitions.get(booking.status, []):
        return JsonResponse({'error': 'Invalid status transition'}, status=400)
    
    # Update status
    booking.status = new_status
    booking.save()
    
    # Create notification
    if new_status == 'accepted':
        Notification.objects.create(
            user=booking.customer,
            title="Booking Accepted",
            message=f"Your booking for {booking.service.title} has been accepted by {booking.provider.user.username}",
            notification_type="booking_update",
            related_id=booking.id
        )
    elif new_status == 'rejected':
        Notification.objects.create(
            user=booking.customer,
            title="Booking Rejected",
            message=f"Your booking for {booking.service.title} has been rejected by {booking.provider.user.username}",
            notification_type="booking_update",
            related_id=booking.id
        )
    elif new_status == 'completed':
        Notification.objects.create(
            user=booking.customer,
            title="Service Completed",
            message=f"Your service {booking.service.title} has been marked as completed by {booking.provider.user.username}",
            notification_type="booking_completed",
            related_id=booking.id
        )
    elif new_status == 'cancelled':
        Notification.objects.create(
            user=booking.provider.user if request.user == booking.customer else booking.customer,
            title="Booking Cancelled",
            message=f"Booking for {booking.service.title} has been cancelled",
            notification_type="booking_update",
            related_id=booking.id
        )
    
    return JsonResponse({'success': True, 'new_status': new_status})

@login_required
def booking_list(request):
    """User's booking list"""
    bookings = Booking.objects.filter(customer=request.user).order_by('-created_at')
    
    # Filter by status if provided
    status_filter = request.GET.get('status')
    if status_filter and status_filter in dict(Booking.STATUS_CHOICES):
        bookings = bookings.filter(status=status_filter)
    
    context = {
        'bookings': bookings,
        'status_filter': status_filter,
        'booking_status_choices': Booking.STATUS_CHOICES,
    }
    
    return render(request, 'bookings/booking_list.html', context)

def calculate_simple_distance(lat, lng):
    """Simple distance calculation for demo purposes"""
    # In production, replace with Google Maps Distance Matrix API
    if lat and lng:
        # Simple calculation - just return a fixed distance for demo
        return Decimal('5.0')
    return Decimal('5.0')  # Default 5km