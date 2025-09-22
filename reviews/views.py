from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.utils import timezone
import json

from .models import Review, ReviewMedia
from .forms import ReviewForm, ReviewMediaForm
from bookings.models import Booking
from notifications.models import Notification

@login_required
def create_review(request, booking_id):
    """Create review modal view"""
    booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
    
    # Check if booking can be reviewed
    if booking.status != 'completed':
        return JsonResponse({'error': 'Can only review completed bookings'}, status=400)
    
    # Check if review already exists
    if hasattr(booking, 'review'):
        return JsonResponse({'error': 'You have already reviewed this booking'}, status=400)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        media_form = ReviewMediaForm(request.POST, request.FILES)
        
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Create review
                    review = form.save(commit=False)
                    review.booking = booking
                    review.customer = request.user
                    review.provider = booking.provider
                    review.service = booking.service
                    review.is_verified = True  # Verified since it's from actual booking
                    
                    # Simple sentiment analysis placeholder
                    review = analyze_sentiment(review)
                    
                    review.save()
                    
                    # Handle media if provided
                    if media_form.is_valid() and (media_form.cleaned_data.get('image') or media_form.cleaned_data.get('video_url')):
                        media = media_form.save(commit=False)
                        media.review = review
                        media.save()
                    
                    # Create notification for provider
                    Notification.objects.create(
                        user=review.provider.user,
                        title="New Review Received",
                        message=f"{review.customer.username} left a {review.rating}-star review for your service",
                        notification_type='review',
                        related_id=review.id
                    )
                    
                    return JsonResponse({
                        'success': True,
                        'review_id': review.id,
                        'message': 'Thank you for your review!'
                    })
                    
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': str(e)
                })
        
        else:
            errors = {}
            if form.errors:
                errors.update({field: error.get_json_data() for field, error in form.errors.items()})
            if media_form.errors:
                errors.update({f'media_{field}': error.get_json_data() for field, error in media_form.errors.items()})
            
            return JsonResponse({
                'success': False,
                'errors': errors
            })
    
    else:
        form = ReviewForm()
        media_form = ReviewMediaForm()
        
        context = {
            'booking': booking,
            'form': form,
            'media_form': media_form,
        }
        
        return render(request, 'reviews/create_review_modal.html', context)

@login_required
def edit_review(request, review_id):
    """Edit review modal view"""
    review = get_object_or_404(Review, id=review_id, customer=request.user)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=review)
        media_form = ReviewMediaForm(request.POST, request.FILES)
        
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Update review with sentiment analysis
                    updated_review = form.save(commit=False)
                    updated_review = analyze_sentiment(updated_review)
                    updated_review.save()
                    
                    # Handle media if provided
                    if media_form.is_valid() and (media_form.cleaned_data.get('image') or media_form.cleaned_data.get('video_url')):
                        # Delete existing media
                        review.media.all().delete()
                        
                        media = media_form.save(commit=False)
                        media.review = review
                        media.save()
                    
                    return JsonResponse({
                        'success': True,
                        'message': 'Review updated successfully!'
                    })
                    
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': str(e)
                })
        
        else:
            errors = {}
            if form.errors:
                errors.update({field: error.get_json_data() for field, error in form.errors.items()})
            if media_form.errors:
                errors.update({f'media_{field}': error.get_json_data() for field, error in media_form.errors.items()})
            
            return JsonResponse({
                'success': False,
                'errors': errors
            })
    
    else:
        form = ReviewForm(instance=review)
        
        # Get existing media if any
        media_data = {}
        if review.media.exists():
            media = review.media.first()
            media_form = ReviewMediaForm(instance=media)
            media_data = {
                'has_media': True,
                'image_url': media.image.url if media.image else None,
                'video_url': media.video_url,
                'caption': media.caption
            }
        else:
            media_form = ReviewMediaForm()
            media_data = {'has_media': False}
        
        context = {
            'review': review,
            'form': form,
            'media_form': media_form,
            'media_data': media_data,
        }
        
        return render(request, 'reviews/edit_review_modal.html', context)

@login_required
def review_detail(request, review_id):
    """Review detail modal view"""
    review = get_object_or_404(Review, id=review_id, is_public=True)
    
    context = {
        'review': review,
    }
    
    return render(request, 'reviews/review_detail_modal.html', context)

@login_required
@require_http_methods(["DELETE"])
def delete_review(request, review_id):
    """Delete a review"""
    review = get_object_or_404(Review, id=review_id, customer=request.user)
    
    try:
        # Store provider reference before deletion
        provider = review.provider
        review.delete()
        
        # Update provider rating
        reviews = Review.objects.filter(provider=provider, is_public=True)
        if reviews.exists():
            avg_rating = reviews.aggregate(models.Avg('rating'))['rating__avg']
            provider.rating = round(avg_rating, 1)
        else:
            provider.rating = 0.0
        provider.save()
        
        return JsonResponse({'success': True, 'message': 'Review deleted successfully'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

def provider_reviews(request, provider_id):
    """Get reviews for a provider"""
    from providers.models import ProviderProfile
    provider = get_object_or_404(ProviderProfile, id=provider_id)
    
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
    
    return render(request, 'reviews/provider_reviews_modal.html', context)

# Sentiment analysis placeholder function
def analyze_sentiment(review):
    """
    Placeholder for sentiment analysis.
    In production, integrate with an AI service like:
    - Google Cloud Natural Language API
    - AWS Comprehend
    - Hugging Face Transformers
    """
    # Simple keyword-based sentiment analysis for demo
    positive_keywords = ['great', 'excellent', 'awesome', 'amazing', 'wonderful', 'perfect', 'good', 'nice']
    negative_keywords = ['bad', 'terrible', 'awful', 'horrible', 'poor', 'disappointing', 'waste']
    
    comment = review.comment.lower()
    positive_count = sum(1 for word in positive_keywords if word in comment)
    negative_count = sum(1 for word in negative_keywords if word in comment)
    
    if positive_count > negative_count:
        review.sentiment_score = 0.7
        review.sentiment_label = 'positive'
    elif negative_count > positive_count:
        review.sentiment_score = -0.7
        review.sentiment_label = 'negative'
    else:
        review.sentiment_score = 0.0
        review.sentiment_label = 'neutral'
    
    return review