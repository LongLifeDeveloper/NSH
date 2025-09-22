import stripe
from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from django.utils import timezone
import json

from .models import Payment, Payout, CommissionEarning
from .forms import PayoutRequestForm
from bookings.models import Booking
from notifications.models import Notification

# Initialize Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY

@login_required
def create_stripe_payment(request, booking_id):
    """Create Stripe payment intent"""
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    
    # Check if payment already exists
    if hasattr(booking, 'payment'):
        return JsonResponse({'error': 'Payment already exists for this booking'}, status=400)
    
    try:
        # Create Stripe payment intent
        intent = stripe.PaymentIntent.create(
            amount=int(booking.total_amount * 100),  # Convert to cents
            currency='usd',
            metadata={
                'booking_id': booking.id,
                'customer_id': request.user.id,
                'provider_id': booking.provider.user.id,
                'service': booking.service.title
            },
            automatic_payment_methods={
                'enabled': True,
            },
        )
        
        # Create payment record
        payment = Payment.objects.create(
            booking=booking,
            customer=request.user,
            provider=booking.provider.user,
            payment_method='stripe',
            amount=booking.total_amount,
            commission=booking.commission,
            provider_amount=booking.get_provider_amount(),
            stripe_payment_intent_id=intent.id,
            stripe_client_secret=intent.client_secret,
            status='processing'
        )
        
        return JsonResponse({
            'success': True,
            'client_secret': intent.client_secret,
            'payment_intent_id': intent.id,
            'payment_id': payment.id
        })
        
    except stripe.error.StripeError as e:
        return JsonResponse({'error': str(e)}, status=400)
    except Exception as e:
        return JsonResponse({'error': 'An error occurred while creating payment'}, status=500)

@login_required
def payment_success(request, booking_id):
    """Payment success page"""
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    payment = get_object_or_404(Payment, booking=booking)
    
    context = {
        'booking': booking,
        'payment': payment,
    }
    
    return render(request, 'payments/payment_success_modal.html', context)

@login_required
def payment_failure(request, booking_id):
    """Payment failure page"""
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    payment = get_object_or_404(Payment, booking=booking)
    
    context = {
        'booking': booking,
        'payment': payment,
    }
    
    return render(request, 'payments/payment_failure_modal.html', context)

@csrf_exempt
@require_http_methods(["POST"])
def stripe_webhook(request):
    """Handle Stripe webhooks"""
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        # Invalid payload
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        return HttpResponse(status=400)
    
    # Handle the event
    if event['type'] == 'payment_intent.succeeded':
        payment_intent = event['data']['object']
        handle_payment_success(payment_intent)
    elif event['type'] == 'payment_intent.payment_failed':
        payment_intent = event['data']['object']
        handle_payment_failure(payment_intent)
    # ... handle other event types
    
    return HttpResponse(status=200)

def handle_payment_success(payment_intent):
    """Handle successful payment"""
    try:
        payment = Payment.objects.get(
            stripe_payment_intent_id=payment_intent['id'],
            status='processing'
        )
        
        with transaction.atomic():
            payment.status = 'completed'
            payment.transaction_id = payment_intent['id']
            payment.save()
            
            # Update booking status
            payment.booking.status = 'accepted'
            payment.booking.save()
            
            # Create notification for provider
            Notification.objects.create(
                user=payment.provider,
                title="Payment Received",
                message=f"Payment of ${payment.amount} has been received for booking #{payment.booking.id}",
                notification_type='booking_update',
                related_id=payment.booking.id
            )
            
            # Update commission earnings
            update_commission_earnings(payment.commission)
            
    except Payment.DoesNotExist:
        pass
    except Exception as e:
        # Log error
        print(f"Error handling payment success: {e}")

def handle_payment_failure(payment_intent):
    """Handle failed payment"""
    try:
        payment = Payment.objects.get(
            stripe_payment_intent_id=payment_intent['id'],
            status='processing'
        )
        
        payment.status = 'failed'
        payment.failure_reason = payment_intent.get('last_payment_error', {}).get('message', 'Unknown error')
        payment.save()
        
    except Payment.DoesNotExist:
        pass

def update_commission_earnings(commission_amount):
    """Update daily commission earnings"""
    today = timezone.now().date()
    
    try:
        earnings = CommissionEarning.objects.get(date=today)
        earnings.total_commission += commission_amount
        earnings.total_bookings += 1
        earnings.save()
    except CommissionEarning.DoesNotExist:
        CommissionEarning.objects.create(
            date=today,
            total_commission=commission_amount,
            total_bookings=1
        )

@login_required
def confirm_cash_payment(request, booking_id):
    """Confirm cash payment"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check permissions
    if request.user != booking.provider.user:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        with transaction.atomic():
            # Create payment record
            payment = Payment.objects.create(
                booking=booking,
                customer=booking.customer,
                provider=booking.provider.user,
                payment_method='cash',
                amount=booking.total_amount,
                commission=booking.commission,
                provider_amount=booking.get_provider_amount(),
                status='completed',
                provider_received=True  # For cash payments, provider receives immediately
            )
            
            # Update booking status
            booking.status = 'accepted'
            booking.save()
            
            # Update commission earnings
            update_commission_earnings(booking.commission)
            
            return JsonResponse({
                'success': True,
                'message': 'Cash payment confirmed successfully'
            })
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
def payout_request(request):
    """Request payout modal"""
    if not request.user.profile.is_provider:
        return JsonResponse({'error': 'Only providers can request payouts'}, status=403)
    
    # Calculate available balance
    available_balance = calculate_available_balance(request.user)
    
    if request.method == 'POST':
        form = PayoutRequestForm(request.POST)
        
        if form.is_valid():
            try:
                payout = form.save(commit=False)
                payout.provider = request.user
                
                # Validate amount
                if payout.amount > available_balance:
                    return JsonResponse({
                        'success': False,
                        'error': 'Amount exceeds available balance'
                    })
                
                payout.save()
                
                return JsonResponse({
                    'success': True,
                    'message': 'Payout request submitted successfully',
                    'payout_id': payout.id
                })
                
            except Exception as e:
                return JsonResponse({'error': str(e)}, status=400)
        
        else:
            errors = {field: error.get_json_data() for field, error in form.errors.items()}
            return JsonResponse({'success': False, 'errors': errors})
    
    else:
        form = PayoutRequestForm()
        
        context = {
            'form': form,
            'available_balance': available_balance,
            'pending_payouts': Payout.objects.filter(provider=request.user, status='pending'),
            'completed_payouts': Payout.objects.filter(provider=request.user, status='completed'),
        }
        
        return render(request, 'payments/payout_request_modal.html', context)

def calculate_available_balance(user):
    """Calculate available balance for payout"""
    # Sum of completed payments minus commission and already paid out amounts
    completed_payments = Payment.objects.filter(
        provider=user,
        status='completed',
        provider_received=False
    )
    
    total_available = sum(payment.provider_amount for payment in completed_payments)
    return total_available

@login_required
def payment_history(request):
    """Payment history page"""
    payments = Payment.objects.filter(customer=request.user).order_by('-created_at')
    
    context = {
        'payments': payments,
    }
    
    return render(request, 'payments/payment_history.html', context)