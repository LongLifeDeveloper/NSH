from django import forms
from .models import Review, ReviewMedia

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'title', 'comment', 'would_recommend', 'tip_amount']
        widgets = {
            'rating': forms.HiddenInput(),  # We'll handle rating with JavaScript
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500',
                'placeholder': 'Title your review (optional)'
            }),
            'comment': forms.Textarea(attrs={
                'rows': 4,
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500',
                'placeholder': 'Share your experience... (max 1500 characters)',
                'maxlength': '1500'
            }),
            'would_recommend': forms.CheckboxInput(attrs={
                'class': 'rounded text-emerald-600 focus:ring-emerald-500'
            }),
            'tip_amount': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500',
                'placeholder': '0.00',
                'min': '0',
                'step': '0.01'
            }),
        }
    
    def clean_comment(self):
        comment = self.cleaned_data.get('comment', '')
        if len(comment) > 1500:
            raise forms.ValidationError("Comment cannot exceed 1500 characters.")
        return comment

class ReviewMediaForm(forms.ModelForm):
    class Meta:
        model = ReviewMedia
        fields = ['image', 'video_url', 'caption']
        widgets = {
            'image': forms.FileInput(attrs={
                'class': 'hidden',
                'accept': 'image/*'
            }),
            'video_url': forms.URLInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500',
                'placeholder': 'YouTube or Vimeo URL (optional)'
            }),
            'caption': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500',
                'placeholder': 'Caption (optional)'
            }),
        }