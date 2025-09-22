from django import forms
from .models import Booking
from django.utils import timezone
from datetime import date, time
import re

class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['scheduled_date', 'scheduled_time', 'address', 'special_instructions', 'lat', 'lng']
        widgets = {
            'scheduled_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500',
                'min': timezone.now().date().isoformat()
            }),
            'scheduled_time': forms.TimeInput(attrs={
                'type': 'time',
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500'
            }),
            'address': forms.Textarea(attrs={
                'rows': 3,
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500',
                'placeholder': 'Enter your complete address'
            }),
            'special_instructions': forms.Textarea(attrs={
                'rows': 2,
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500',
                'placeholder': 'Any special instructions for the provider...'
            }),
            'lat': forms.HiddenInput(),
            'lng': forms.HiddenInput(),
        }
    
    def clean_scheduled_date(self):
        scheduled_date = self.cleaned_data.get('scheduled_date')
        if scheduled_date and scheduled_date < timezone.now().date():
            raise forms.ValidationError("Please select a future date.")
        return scheduled_date
    
    def clean_scheduled_time(self):
        scheduled_time = self.cleaned_data.get('scheduled_time')
        scheduled_date = self.cleaned_data.get('scheduled_date')
        
        if scheduled_date == timezone.now().date() and scheduled_time:
            current_time = timezone.now().time()
            if scheduled_time < current_time:
                raise forms.ValidationError("Please select a future time for today.")
        
        return scheduled_time
    
    def clean_address(self):
        address = self.cleaned_data.get('address')
        if address and len(address.strip()) < 10:
            raise forms.ValidationError("Please provide a complete address.")
        return address