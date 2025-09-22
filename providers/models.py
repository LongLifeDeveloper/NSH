from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
import os

def validate_image_extension(value):
    ext = os.path.splitext(value.name)[1]
    valid_extensions = ['.jpg', '.jpeg', '.png']
    if not ext.lower() in valid_extensions:
        raise ValidationError('Unsupported file extension. Please upload a JPG or PNG image.')

def validate_file_size(value):
    filesize = value.size
    if filesize > 5 * 1024 * 1024:  # 5MB
        raise ValidationError("The maximum file size that can be uploaded is 5MB")

class ProviderProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    bio = models.TextField()
    skills = models.TextField(help_text="List your skills separated by commas")
    video_url = models.URLField(blank=True, null=True)
    min_price = models.DecimalField(max_digits=10, decimal_places=2, default=50.00)
    is_approved = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    rating = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # CNIC fields
    cnic_front = models.ImageField(
        upload_to='cnic/',
        validators=[validate_image_extension, validate_file_size]
    )
    cnic_back = models.ImageField(
        upload_to='cnic/',
        validators=[validate_image_extension, validate_file_size]
    )
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"
    
    def can_accept_bookings(self):
        return self.is_approved and self.is_verified
    
    def clean(self):
        # Check if gallery has at least 2 images and 1 video
        if self.pk:  # Only check if instance already exists
            image_count = self.gallery_set.filter(image__isnull=False).count()
            has_video = self.video_url or self.gallery_set.filter(video_url__isnull=False).exists()
            
            if image_count < 2 or not has_video:
                raise ValidationError("Provider must have at least 2 images and 1 video in their gallery")

class ProviderGallery(models.Model):
    provider = models.ForeignKey(ProviderProfile, on_delete=models.CASCADE)
    image = models.ImageField(
        upload_to='provider_gallery/',
        blank=True,
        null=True,
        validators=[validate_image_extension, validate_file_size]
    )
    video_url = models.URLField(blank=True, null=True)
    caption = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def clean(self):
        if not self.image and not self.video_url:
            raise ValidationError("Either image or video URL must be provided")
        
        if self.image and self.video_url:
            raise ValidationError("Cannot have both image and video URL")
    
    def __str__(self):
        return f"Media for {self.provider.user.username}"