from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from BookingApp.models import UserProfile
import re


class SignupForm(forms.Form):
    """
    Custom signup form — uses email as the login identifier.
    Does NOT extend UserCreationForm to avoid username field conflicts.
    """
    first_name = forms.CharField(max_length=50, required=True,
        widget=forms.TextInput(attrs={'placeholder': 'First Name'}))
    last_name = forms.CharField(max_length=50, required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Last Name'}))
    email = forms.EmailField(required=True,
        widget=forms.EmailInput(attrs={'placeholder': 'your@email.com'}))
    phone = forms.CharField(max_length=15, required=False,
        widget=forms.TextInput(attrs={'placeholder': '+91 9876543210'}))
    password1 = forms.CharField(label='Password', min_length=8,
        widget=forms.PasswordInput(attrs={'placeholder': 'Min. 8 characters'}))
    password2 = forms.CharField(label='Confirm Password',
        widget=forms.PasswordInput(attrs={'placeholder': 'Repeat password'}))

    def clean_email(self):
        email = self.cleaned_data.get('email', '').lower().strip()
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '')
        if phone:
            digits = re.sub(r'\D', '', phone)
            if len(digits) < 10:
                raise forms.ValidationError("Enter a valid 10-digit phone number.")
        return phone

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1', '')
        p2 = cleaned.get('password2', '')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', "Passwords do not match.")
        return cleaned

    def save(self):
        email = self.cleaned_data['email'].lower().strip()
        user = User.objects.create_user(
            username=email,                          # username = email
            email=email,
            password=self.cleaned_data['password1'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data.get('last_name', ''),
        )
        UserProfile.objects.create(
            user=user,
            phone=self.cleaned_data.get('phone', '')
        )
        return user


class LoginForm(AuthenticationForm):
    """
    The SignupForm stores the email as the username field.
    So AuthenticationForm's username field effectively accepts an email address.
    We just relabel it here.
    """
    username = forms.EmailField(
        label='Email Address',
        widget=forms.EmailInput(attrs={
            'placeholder': 'your@email.com',
            'class': 'form-control',
            'autofocus': True,
        }))
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter your password',
            'class': 'form-control',
        }))

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            return username.lower().strip()
        return username


class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50,
        widget=forms.TextInput())
    last_name = forms.CharField(max_length=50, required=False,
        widget=forms.TextInput())
    email = forms.EmailField(
        widget=forms.EmailInput())
    phone = forms.CharField(max_length=15, required=False,
        widget=forms.TextInput())
    date_of_birth = forms.DateField(required=False,
        widget=forms.DateInput(attrs={'type': 'date'}))

    class Meta:
        model  = UserProfile
        fields = ['phone', 'date_of_birth']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial  = user.last_name
            self.fields['email'].initial      = user.email