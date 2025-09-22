from django.db import models
from django.contrib.auth.models import User
from services.models import Service
from providers.models import ProviderProfile
from django.core.validators import MinValueValidator
from decimal import Decimal
import math

class Booking(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rejected', 'Rejected'),
    )
    
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    provider = models.ForeignKey(ProviderProfile, on_delete=models.CASCADE, related_name='bookings')
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='bookings')
    
    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    address = models.TextField()
    special_instructions = models.TextField(blank=True)
    
    # Location coordinates
    lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    # Pricing information
    distance_km = models.DecimalField(max_digits=6, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    distance_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    base_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    commission = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Booking #{self.id} - {self.customer.username} to {self.provider.user.username}"
    
    def calculate_distance_fee(self, distance_km):
        """Calculate distance fee based on distance in km"""
        # 50 units per km as specified in requirements
        return Decimal(distance_km) * Decimal('50.00')
    
    def apply_commission(self):
        """Calculate commission (5% of total amount)"""
        self.commission = self.total_amount * Decimal('0.05')
        return self.commission
    
    def get_provider_amount(self):
        """Calculate amount provider receives after commission"""
        return self.total_amount - self.commission
    
    def save(self, *args, **kwargs):
        # Set base price from service if not set
        if not self.base_price and self.service:
            self.base_price = self.service.price
        
        # Calculate total amount if not set
        if not self.total_amount and self.base_price and self.distance_fee:
            self.total_amount = self.base_price + self.distance_fee
        
        # Calculate commission before saving
        if not self.commission and self.total_amount:
            self.apply_commission()
        
        super().save(*args, **kwargs)
    
    def can_be_reviewed(self):
        """Check if booking can be reviewed"""
        return self.status == 'completed'
    
    def can_be_cancelled(self):
        """Check if booking can be cancelled"""
        return self.status in ['pending', 'accepted']