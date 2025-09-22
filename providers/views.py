from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import FileSystemStorage
from django.db import transaction
from django.core.exceptions import ValidationError
import json
import os

from .models import ProviderProfile, ProviderGallery
from .forms import ProviderProfileForm, ProviderGalleryForm
from services.models import Service
from bookings.models import Booking
from notifications.models import Notification
from reviews.models import Review

@login_required
def onboard(request):
    """Provider onboarding wizard view"""
    try:
        # Check if user already has a provider profile
        profile = ProviderProfile.objects.get(user=request.user)
        return redirect('provider_dashboard')
    except ProviderProfile.DoesNotExist:
        pass
    
    return render(request, 'providers/onboard_modal.html')

@csrf_exempt
@login_required
def onboard_submit(request):
    """AJAX endpoint for submitting provider onboarding data"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            step = data.get('step')
            
            if step == 1:
                # Step 1: Basic profile info
                form = ProviderProfileForm(data)
                if form.is_valid():
                    # Save basic profile info to session
                    request.session['onboarding_data'] = {
                        'step1': form.cleaned_data
                    }
                    return JsonResponse({'success': True, 'message': 'Step 1 completed'})
                else:
                    return JsonResponse({'success': False, 'errors': form.errors})
            
            elif step == 2:
                # Step 2: Services and pricing
                services_data = data.get('services', [])
                request.session['onboarding_data']['step2'] = services_data
                return JsonResponse({'success': True, 'message': 'Step 2 completed'})
            
            elif step == 3:
                # Step 3: Gallery upload (handled via separate file upload endpoint)
                return JsonResponse({'success': True, 'message': 'Step 3 will be handled by file upload'})
            
            elif step == 4:
                # Final submission
                onboarding_data = request.session.get('onboarding_data', {})
                
                # Create provider profile
                profile_data = onboarding_data.get('step1', {})
                provider = ProviderProfile.objects.create(
                    user=request.user,
                    title=profile_data.get('title'),
                    bio=profile_data.get('bio'),
                    skills=profile_data.get('skills'),
                    min_price=profile_data.get('min_price', 50.00)
                )
                
                # Update user profile to mark as provider
                user_profile = request.user.profile
                user_profile.is_provider = True
                user_profile.save()
                
                # Clear session data
                if 'onboarding_data' in request.session:
                    del request.session['onboarding_data']
                
                return JsonResponse({
                    'success': True, 
                    'message': 'Profile submitted for verification',
                    'provider_id': provider.id
                })
                
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})

@csrf_exempt
@login_required
def upload_file(request):
    """Handle file uploads for provider onboarding"""
    if request.method == 'POST' and request.FILES:
        file_type = request.POST.get('type')
        file = request.FILES.get('file')
        
        if file:
            fs = FileSystemStorage()
            filename = fs.save(f"onboarding/{request.user.id}/{file.name}", file)
            file_url = fs.url(filename)
            
            # Store file info in session
            if 'uploaded_files' not in request.session:
                request.session['uploaded_files'] = {}
            
            request.session['uploaded_files'][file_type] = {
                'filename': filename,
                'url': file_url
            }
            request.session.modified = True
            
            return JsonResponse({'success': True, 'url': file_url})
    
    return JsonResponse({'success': False, 'error': 'File upload failed'})

@login_required
def provider_dashboard(request):
    """Provider dashboard view"""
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
    
    return render(request, 'providers/provider_dashboard.html', context)

@login_required
def provider_profile(request):
    """Provider profile management view"""
    provider = get_object_or_404(ProviderProfile, user=request.user)
    
    if request.method == 'POST':
        form = ProviderProfileForm(request.POST, request.FILES, instance=provider)
        if form.is_valid():
            form.save()
            return JsonResponse({'success': True, 'message': 'Profile updated successfully'})
        else:
            errors = {field: error.get_json_data() for field, error in form.errors.items()}
            return JsonResponse({'success': False, 'errors': errors})
    
    else:
        form = ProviderProfileForm(instance=provider)
        services = Service.objects.filter(provider=provider, is_active=True)
        
        context = {
            'provider': provider,
            'form': form,
            'services': services,
        }
        
        return render(request, 'providers/provider_profile.html', context)

@login_required
def provider_services(request):
    """Provider services management view"""
    provider = get_object_or_404(ProviderProfile, user=request.user)
    services = Service.objects.filter(provider=provider)
    
    context = {
        'provider': provider,
        'services': services,
    }
    
    return render(request, 'providers/provider_services.html', context)

@login_required
def provider_bookings(request):
    """Provider bookings management view"""
    provider = get_object_or_404(ProviderProfile, user=request.user)
    bookings = provider.bookings.all().order_by('-created_at')
    
    # Filter by status if provided
    status_filter = request.GET.get('status')
    if status_filter and status_filter in dict(Booking.STATUS_CHOICES):
        bookings = bookings.filter(status=status_filter)
    
    context = {
        'provider': provider,
        'bookings': bookings,
        'status_filter': status_filter,
    }
    
    return render(request, 'providers/provider_bookings.html', context)

@login_required
def provider_reviews(request):
    """Provider reviews view"""
    provider = get_object_or_404(ProviderProfile, user=request.user)
    reviews = Review.objects.filter(provider=provider, is_public=True).order_by('-created_at')
    
    # Calculate rating distribution
    rating_distribution = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    for review in reviews:
        rating_distribution[review.rating] += 1
    
    total_reviews = reviews.count()
    for rating in rating_distribution:
        if total_reviews > 0:
            rating_distribution[rating] = (rating_distribution[rating] / total_reviews) * 100
        else:
            rating_distribution[rating] = 0
    
    context = {
        'provider': provider,
        'reviews': reviews,
        'rating_distribution': rating_distribution,
        'total_reviews': total_reviews,
        'average_rating': provider.rating,
    }
    
    return render(request, 'providers/provider_reviews.html', context)

def provider_preview(request, provider_id):
    """Provider preview modal view"""
    provider = get_object_or_404(ProviderProfile, id=provider_id, is_approved=True)
    services = Service.objects.filter(provider=provider, is_active=True)
    reviews = Review.objects.filter(provider=provider, is_public=True).order_by('-created_at')[:5]
    
    context = {
        'provider': provider,
        'services': services,
        'reviews': reviews,
    }
    
    return render(request, 'providers/provider_preview_modal.html', context)

@staff_member_required
def admin_provider_approval(request):
    """Admin view for provider approval"""
    pending_providers = ProviderProfile.objects.filter(is_approved=False, is_verified=False)
    approved_providers = ProviderProfile.objects.filter(is_approved=True, is_verified=True)
    
    context = {
        'pending_providers': pending_providers,
        'approved_providers': approved_providers,
    }
    
    return render(request, 'providers/admin_approval.html', context)

@staff_member_required
@require_http_methods(["POST"])
def approve_provider(request, provider_id):
    """Approve a provider"""
    provider = get_object_or_404(ProviderProfile, id=provider_id)
    
    try:
        provider.is_approved = True
        provider.is_verified = True
        provider.save()
        
        # Send notification to provider
        Notification.objects.create(
            user=provider.user,
            title="Provider Application Approved",
            message="Congratulations! Your provider application has been approved. You can now accept bookings.",
            notification_type='provider_approved',
            related_id=provider.id
        )
        
        return JsonResponse({'success': True, 'message': 'Provider approved successfully'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@staff_member_required
@require_http_methods(["POST"])
def reject_provider(request, provider_id):
    """Reject a provider"""
    provider = get_object_or_404(ProviderProfile, id=provider_id)
    reason = request.POST.get('reason', '')
    
    try:
        # Send notification to provider with reason
        Notification.objects.create(
            user=provider.user,
            title="Provider Application Rejected",
            message=f"Your provider application was rejected. Reason: {reason}",
            notification_type='provider_rejected',
            related_id=provider.id
        )
        
        # Delete the provider profile
        provider.delete()
        
        return JsonResponse({'success': True, 'message': 'Provider rejected successfully'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
def add_service(request):
    """Add new service for provider"""
    provider = get_object_or_404(ProviderProfile, user=request.user)
    
    if request.method == 'POST':
        # Handle service creation
        try:
            service_data = {
                'title': request.POST.get('title'),
                'description': request.POST.get('description'),
                'price': request.POST.get('price'),
                'duration_hours': request.POST.get('duration_hours', 1),
                'category_id': request.POST.get('category'),
            }
            
            service = Service.objects.create(
                provider=provider,
                **service_data
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Service added successfully',
                'service_id': service.id
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
@require_http_methods(["DELETE"])
def delete_service(request, service_id):
    """Delete a service"""
    service = get_object_or_404(Service, id=service_id, provider__user=request.user)
    
    try:
        service.delete()
        return JsonResponse({'success': True, 'message': 'Service deleted successfully'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
def earnings_report(request):
    """Provider earnings report"""
    provider = get_object_or_404(ProviderProfile, user=request.user)
    
    # Calculate earnings data
    completed_bookings = provider.bookings.filter(status='completed')
    total_earnings = sum(booking.get_provider_amount() for booking in completed_bookings)
    pending_earnings = sum(booking.get_provider_amount() for booking in provider.bookings.filter(status__in=['pending', 'accepted', 'in_progress']))
    
    # Monthly earnings
    monthly_earnings = {}
    for booking in completed_bookings:
        month = booking.created_at.strftime('%Y-%m')
        if month not in monthly_earnings:
            monthly_earnings[month] = 0
        monthly_earnings[month] += float(booking.get_provider_amount())
    
    context = {
        'provider': provider,
        'total_earnings': total_earnings,
        'pending_earnings': pending_earnings,
        'monthly_earnings': monthly_earnings,
        'completed_bookings_count': completed_bookings.count(),
    }
    
    return render(request, 'providers/earnings_report.html', context)