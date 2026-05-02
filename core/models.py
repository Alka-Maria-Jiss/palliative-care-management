from django.db import models
from django.contrib.auth.models import AbstractUser

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('DOCTOR', 'Doctor'),
        ('PATIENT', 'Patient'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='PATIENT')

    def __str__(self):
        name = self.get_full_name() or self.username
        return f"{name} ({self.role.capitalize()})"

class PatientProfile(models.Model):
    GENDER_CHOICES = (
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    )
    CATEGORY_CHOICES = (
        ('Cancer Care', 'Cancer Care'),
        ('Elderly Care', 'Elderly Care'),
        ('Chronic Illness', 'Chronic Illness'),
        ('Pain Management', 'Pain Management'),
    )
    
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='patient_profile')
    dob = models.DateField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    phone = models.CharField(max_length=15)
    emergency_contact = models.CharField(max_length=15)
    house_name = models.CharField(max_length=100)
    place = models.CharField(max_length=100)
    panchayath = models.CharField(max_length=100)
    ward_number = models.CharField(max_length=10)
    pincode = models.CharField(max_length=10)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)

    def __str__(self):
        return self.user.get_full_name() or self.user.username

class Appointment(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    )
    TIME_SLOT_CHOICES = (
        ('9:00–9:30 AM', '9:00–9:30 AM'),
        ('9:30–10:00 AM', '9:30–10:00 AM'),
        ('10:00–10:30 AM', '10:00–10:30 AM'),
        ('10:30–11:00 AM', '10:30–11:00 AM'),
        ('11:00–11:30 AM', '11:00–11:30 AM'),
        ('11:30–12:00 PM', '11:30–12:00 PM'),
        ('1:00–1:30 PM', '1:00–1:30 PM'),
        ('1:30–2:00 PM', '1:30–2:00 PM'),
        ('2:00–2:30 PM', '2:00–2:30 PM'),
        ('2:30–3:00 PM', '2:30–3:00 PM'),
        ('3:00–3:30 PM', '3:00–3:30 PM'),
        ('3:30–4:00 PM', '3:30–4:00 PM'),
    )
    patient = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='appointments_as_patient')
    doctor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='appointments_as_doctor')
    appointment_date = models.DateField()
    time_slot = models.CharField(max_length=20, choices=TIME_SLOT_CHOICES, default='9:00–9:30 AM')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['doctor', 'appointment_date', 'time_slot'], name='unique_doctor_time_slot')
        ]

    def __str__(self):
        return f"Appt: {self.patient.username} with {self.doctor.username} on {self.appointment_date} at {self.time_slot}"

class MedicalRecord(models.Model):
    patient = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='medical_records')
    diagnosis = models.TextField()
    notes = models.TextField()
    updated_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='updated_records')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Record for {self.patient.username} - {self.updated_at.date()}"
