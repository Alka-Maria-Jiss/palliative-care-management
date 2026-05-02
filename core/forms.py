from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser, PatientProfile, Appointment, MedicalRecord
from django.utils import timezone
import re

class PatientRegistrationForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    email = forms.EmailField(required=True)
    username = forms.CharField(max_length=150, required=True)
    password = forms.CharField(widget=forms.PasswordInput(), required=True)
    
    dob = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    gender = forms.ChoiceField(choices=PatientProfile.GENDER_CHOICES)
    phone = forms.CharField(max_length=15)
    emergency_contact = forms.CharField(max_length=15)
    house_name = forms.CharField(max_length=100)
    place = forms.CharField(max_length=100)
    panchayath = forms.CharField(max_length=100)
    ward_number = forms.CharField(max_length=10)
    pincode = forms.CharField(max_length=10)
    category = forms.ChoiceField(choices=PatientProfile.CATEGORY_CHOICES)

    class Meta:
        model = PatientProfile
        fields = ['dob', 'gender', 'phone', 'emergency_contact', 'house_name', 'place', 'panchayath', 'ward_number', 'pincode', 'category']

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if not email.endswith('@gmail.com'):
            raise forms.ValidationError("Email must contain @gmail.com")
        if ' ' in email:
            raise forms.ValidationError("Email cannot contain spaces")
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if not phone.isdigit():
            raise forms.ValidationError("Phone number must contain only digits")
        if len(phone) < 10:
            raise forms.ValidationError("Phone number must be at least 10 digits")
        return phone

    def clean_dob(self):
        dob = self.cleaned_data.get('dob')
        if dob > timezone.now().date():
            raise forms.ValidationError("Date of Birth cannot be in the future")
        return dob

    def save(self, commit=True):
        user = CustomUser.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['email'],
            password=self.cleaned_data['password'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            role='PATIENT'
        )
        profile = super().save(commit=False)
        profile.user = user
        if commit:
            profile.save()
        return profile

class DoctorRegistrationForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    email = forms.EmailField(required=True)
    username = forms.CharField(max_length=150, required=True)
    password = forms.CharField(widget=forms.PasswordInput(), required=True)

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'first_name', 'last_name', 'password']

    def save(self, commit=True):
        user = CustomUser.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['email'],
            password=self.cleaned_data['password'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            role='DOCTOR'
        )
        return user

class DoctorChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"Dr. {obj.get_full_name() or obj.username}"

class AppointmentForm(forms.ModelForm):
    doctor = DoctorChoiceField(
        queryset=CustomUser.objects.filter(role='DOCTOR'),
        empty_label=None
    )
    appointment_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))

    class Meta:
        model = Appointment
        fields = ['doctor', 'appointment_date', 'time_slot']

    def clean_appointment_date(self):
        date = self.cleaned_data.get('appointment_date')
        if date and date < timezone.now().date():
            raise forms.ValidationError("Appointment date cannot be in the past")
        return date

    def clean(self):
        cleaned_data = super().clean()
        doctor = cleaned_data.get('doctor')
        appointment_date = cleaned_data.get('appointment_date')
        time_slot = cleaned_data.get('time_slot')

        if doctor and appointment_date and time_slot:
            if Appointment.objects.filter(doctor=doctor, appointment_date=appointment_date, time_slot=time_slot).exists():
                raise forms.ValidationError("This time slot is already booked. Please select a different time or doctor.")

        return cleaned_data

class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ['diagnosis', 'notes']
        widgets = {
            'diagnosis': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Enter diagnosis...'}),
            'notes': forms.Textarea(attrs={'rows': 8, 'placeholder': 'Enter medicines and instructions...'}),
        }

class PatientProfileUpdateForm(forms.ModelForm):
    """Form for doctors to update basic patient details."""
    first_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={'placeholder': 'First Name'}))
    last_name  = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={'placeholder': 'Last Name'}))
    email      = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'placeholder': 'Email'}))

    class Meta:
        model = PatientProfile
        fields = ['phone', 'emergency_contact', 'house_name', 'place',
                  'panchayath', 'ward_number', 'pincode', 'category', 'gender', 'dob']
        widgets = {
            'dob': forms.DateInput(attrs={'type': 'date'}),
            'phone':             forms.TextInput(attrs={'placeholder': 'Phone'}),
            'emergency_contact': forms.TextInput(attrs={'placeholder': 'Emergency Contact'}),
            'house_name':        forms.TextInput(attrs={'placeholder': 'House Name'}),
            'place':             forms.TextInput(attrs={'placeholder': 'Place'}),
            'panchayath':        forms.TextInput(attrs={'placeholder': 'Panchayath'}),
            'ward_number':       forms.TextInput(attrs={'placeholder': 'Ward Number'}),
            'pincode':           forms.TextInput(attrs={'placeholder': 'Pincode'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial  = user.last_name
            self.fields['email'].initial      = user.email


class PatientSelfEditForm(forms.ModelForm):
    """Form for patients to edit their own basic profile details."""
    first_name = forms.CharField(max_length=30, required=True,
        widget=forms.TextInput(attrs={'placeholder': 'First Name'}))
    last_name  = forms.CharField(max_length=30, required=True,
        widget=forms.TextInput(attrs={'placeholder': 'Last Name'}))
    username = forms.CharField(max_length=150, required=True,
        widget=forms.TextInput(attrs={'placeholder': 'Username'}))
    phone = forms.CharField(max_length=15,
        widget=forms.TextInput(attrs={'placeholder': 'Phone number'}))

    class Meta:
        model  = PatientProfile
        fields = ['phone', 'emergency_contact', 'category']
        widgets = {
            'emergency_contact': forms.TextInput(attrs={'placeholder': 'Emergency contact number'}),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '')
        if not phone.isdigit():
            raise forms.ValidationError("Phone number must contain only digits.")
        if len(phone) < 10:
            raise forms.ValidationError("Phone number must be at least 10 digits.")
        return phone

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if CustomUser.objects.filter(username=username).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("This username is already taken. Please choose another.")
        return username

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.user:
            self.fields['first_name'].initial = self.user.first_name
            self.fields['last_name'].initial  = self.user.last_name
            self.fields['username'].initial   = self.user.username

class DoctorProfileUpdateForm(forms.ModelForm):
    """Form for doctors to update their own profile details."""
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'Last Name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'Email'}),
        }

class AdminProfileUpdateForm(forms.ModelForm):
    """Form for admins to update their own profile details."""
    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': 'Username'}),
            'first_name': forms.TextInput(attrs={'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'Last Name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'Email'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if self.user and CustomUser.objects.filter(username=username).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("This username is already taken. Please choose another.")
        return username
