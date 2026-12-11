from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import TargetSite

class TargetSiteForm(forms.ModelForm):
    class Meta:
        model = TargetSite
        fields = ['name', 'url']

class SignUpForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        help_text="Required. Downtime and SSL expiration alerts will be sent here."
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    def clean_email(self):
        email = self.cleaned_data.get('email').lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email
