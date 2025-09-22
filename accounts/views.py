from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

from .forms import CustomUserCreationForm, CustomAuthenticationForm
from django.contrib.auth.decorators import login_required

def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return JsonResponse({'success': True, 'message': 'Registration successful'})
        else:
            errors = {field: error.get_json_data() for field, error in form.errors.items()}
            return JsonResponse({'success': False, 'errors': errors})
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

def login_view(request):
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return JsonResponse({'success': True, 'message': 'Login successful'})
        return JsonResponse({'success': False, 'errors': {'__all__': ['Invalid credentials']}})
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

def logout_view(request):
    logout(request)
    return redirect('/')

@csrf_exempt
def auth_modal(request, action):
    """Return authentication modal content"""
    if action == 'register':
        form = CustomUserCreationForm()
    elif action == 'login':
        form = CustomAuthenticationForm()
    else:
        return JsonResponse({'error': 'Invalid action'}, status=400)
    
    return render(request, f'accounts/{action}_modal.html', {'form': form})

@login_required
def dashboard(request):
    """User dashboard"""
    user = request.user
    
    if user.profile.is_provider:
        return provider_dashboard(request)
    else:
        return customer_dashboard(request)

def provider_dashboard(request):
    """Provider dashboard"""
    provider = get_object_or_404(ProviderProfile, user=request.user)
    
    # Dashboard statistics
    total_bookings = provider.bookings.count()
    completed_bookings = provider.bookings.filter(status='completed').count()
    pending_bookings = provider.bookings.filter(status='pending').count()
    total_earnings = sum(booking.get_provider_amount() for booking in provider.bookings.filter(status='completed'))
    
    # Recent bookings
    recent_bookings = provider.bookings.order_by('-created_at')[:5]
    
    # Recent reviews
    recent_reviews = Review.objects.filter(provider=provider, is_public=True).order_by('-created_at')[:3]
    
    context = {
        'provider': provider,
        'total_bookings': total_bookings,
        'completed_bookings': completed_bookings,
        'pending_bookings': pending_bookings,
        'total_earnings': total_earnings,
        'recent_bookings': recent_bookings,
        'recent_reviews': recent_reviews,
    }
    
    return render(request, 'accounts/provider_dashboard.html', context)

def customer_dashboard(request):
    """Customer dashboard"""
    # Dashboard statistics
    total_bookings = request.user.bookings.count()
    completed_bookings = request.user.bookings.filter(status='completed').count()
    pending_bookings = request.user.bookings.filter(status__in=['pending', 'accepted', 'in_progress']).count()
    total_spent = sum(booking.total_amount for booking in request.user.bookings.filter(status='completed'))
    
    # Recent bookings
    recent_bookings = request.user.bookings.order_by('-created_at')[:5]
    
    # Recent reviews
    recent_reviews = request.user.reviews_given.order_by('-created_at')[:3]
    
    context = {
        'total_bookings': total_bookings,
        'completed_bookings': completed_bookings,
        'pending_bookings': pending_bookings,
        'total_spent': total_spent,
        'recent_bookings': recent_bookings,
        'recent_reviews': recent_reviews,
    }
    
    return render(request, 'accounts/customer_dashboard.html', context)