from django import forms
from .models import ProviderProfile

class ProviderProfileForm(forms.ModelForm):
    class Meta:
        model = ProviderProfile
        fields = ['title', 'bio', 'skills', 'min_price']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
            'skills': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'e.g., Plumbing, Electrical, Carpentry, Painting'
            }),
        }