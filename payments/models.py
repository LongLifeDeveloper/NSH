from django.db import models
from django.contrib.auth.models import User
from bookings.models import Booking
from django.core.validators import MinValueValidator
from decimal import Decimal

class Payment(models.Model):
    PAYMENT_METHODS = (
        ('cash', 'Cash on Service'),
        ('stripe', 'Stripe'),
        ('easypaisa', 'Easypaisa'),
        ('jazzcash', 'JazzCash'),
    )
    
    PAYMENT_STATUS = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('cancelled', 'Cancelled'),
    )
    
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='payment')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments_made')
    provider = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments_received')
    
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    commission = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    provider_amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    provider_received = models.BooleanField(default=False, help_text="Whether provider has received their share")
    
    # Stripe-specific fields
    stripe_payment_intent_id = models.CharField(max_length=100, blank=True, null=True)
    stripe_client_secret = models.CharField(max_length=100, blank=True, null=True)
    
    # Transaction details
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    failure_reason = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payment #{self.id} - {self.booking.service.title} - {self.amount}"
    
    def save(self, *args, **kwargs):
        # Calculate amounts if not set
        if not self.amount and self.booking:
            self.amount = self.booking.total_amount
        
        if not self.commission and self.booking:
            self.commission = self.booking.commission
        
        if not self.provider_amount and self.amount and self.commission:
            self.provider_amount = self.amount - self.commission
        
        super().save(*args, **kwargs)
    
    def can_refund(self):
        """Check if payment can be refunded"""
        return self.status == 'completed' and self.payment_method != 'cash'
    
    def mark_as_paid(self):
        """Mark payment as completed"""
        self.status = 'completed'
        self.save()
    
    def mark_provider_received(self):
        """Mark that provider has received their share"""
        self.provider_received = True
        self.save()

class Payout(models.Model):
    PAYOUT_STATUS = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )
    
    PAYOUT_METHODS = (
        ('bank_transfer', 'Bank Transfer'),
        ('easypaisa', 'Easypaisa'),
        ('jazzcash', 'JazzCash'),
        ('cash', 'Cash'),
    )
    
    provider = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payouts')
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    payment_method = models.CharField(max_length=20, choices=PAYOUT_METHODS)
    status = models.CharField(max_length=20, choices=PAYOUT_STATUS, default='pending')
    
    # Provider payment details
    account_number = models.CharField(max_length=100, blank=True, null=True)
    account_title = models.CharField(max_length=200, blank=True, null=True)
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    
    # Transaction details
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    failure_reason = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payout #{self.id} - {self.provider.username} - {self.amount}"
    
    def mark_as_processed(self):
        """Mark payout as processed"""
        self.status = 'completed'
        self.processed_at = timezone.now()
        self.save()
        
        # Mark related payments as provider received
        payments = Payment.objects.filter(
            provider=self.provider,
            status='completed',
            provider_received=False
        )
        payments.update(provider_received=True)

class CommissionEarning(models.Model):
    """Track platform commission earnings"""
    date = models.DateField()
    total_commission = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_bookings = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
        unique_together = ['date']
    
    def __str__(self):
        return f"Commission Earnings - {self.date} - ${self.total_commission}"