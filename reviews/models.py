from django.db import models
from django.contrib.auth.models import User
from bookings.models import Booking
from providers.models import ProviderProfile
from services.models import Service
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError

class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='review')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews_given')
    provider = models.ForeignKey(ProviderProfile, on_delete=models.CASCADE, related_name='reviews')
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='reviews')
    
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Rating from 1 to 5 stars"
    )
    title = models.CharField(max_length=200, blank=True)
    comment = models.TextField(max_length=1500, help_text="Maximum 1500 characters")
    
    # Optional fields
    would_recommend = models.BooleanField(default=True, help_text="Would you recommend this provider?")
    tip_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0)], help_text="Optional tip amount"
    )
    
    # Sentiment analysis fields (for future AI integration)
    sentiment_score = models.FloatField(null=True, blank=True, help_text="AI sentiment analysis score (-1 to 1)")
    sentiment_label = models.CharField(max_length=20, blank=True, help_text="AI sentiment label")
    
    is_verified = models.BooleanField(default=False, help_text="Verified booking review")
    is_public = models.BooleanField(default=True, help_text="Show this review publicly")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['booking', 'customer']  # One review per booking
    
    def __str__(self):
        return f"Review for {self.provider.user.username} by {self.customer.username} - {self.rating} stars"
    
    def clean(self):
        """Validate that review is for a completed booking"""
        if self.booking.status != 'completed':
            raise ValidationError("Can only review completed bookings.")
        
        # Validate comment length
        if len(self.comment) > 1500:
            raise ValidationError("Comment cannot exceed 1500 characters.")
    
    def save(self, *args, **kwargs):
        # Set related fields if not set
        if not self.provider_id:
            self.provider = self.booking.provider
        if not self.service_id:
            self.service = self.booking.service
        
        self.full_clean()  # Run validation
        super().save(*args, **kwargs)
        
        # Update provider rating after saving
        self.update_provider_rating()
    
    def update_provider_rating(self):
        """Update provider's average rating"""
        reviews = Review.objects.filter(provider=self.provider, is_public=True)
        if reviews.exists():
            avg_rating = reviews.aggregate(models.Avg('rating'))['rating__avg']
            self.provider.rating = round(avg_rating, 1)
            self.provider.save()
    
    def get_star_rating_display(self):
        """Get star rating display"""
        full_stars = '★' * self.rating
        empty_stars = '☆' * (5 - self.rating)
        return f"{full_stars}{empty_stars}"
    
    def can_edit(self, user):
        """Check if user can edit this review"""
        return user == self.customer
    
    def get_sentiment_icon(self):
        """Get sentiment icon based on score"""
        if self.sentiment_score is None:
            return 'help-circle'
        elif self.sentiment_score >= 0.3:
            return 'smile'
        elif self.sentiment_score <= -0.3:
            return 'frown'
        else:
            return 'meh'

class ReviewMedia(models.Model):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='media')
    image = models.ImageField(upload_to='review_media/', blank=True, null=True)
    video_url = models.URLField(blank=True, null=True)
    caption = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def clean(self):
        """Validate that either image or video URL is provided"""
        if not self.image and not self.video_url:
            raise ValidationError("Either image or video URL must be provided.")
    
    def __str__(self):
        return f"Media for review #{self.review.id}"