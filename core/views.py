import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.http import HttpResponse, HttpResponseForbidden, FileResponse
import io
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.db import IntegrityError
from django.http import JsonResponse
from .models import CustomUser, PatientProfile, Appointment, MedicalRecord
from .forms import PatientRegistrationForm, DoctorRegistrationForm, AppointmentForm, MedicalRecordForm, PatientProfileUpdateForm, PatientSelfEditForm, DoctorProfileUpdateForm, AdminProfileUpdateForm

# Role checks
def is_admin(user):
    return user.is_authenticated and user.role == 'ADMIN'

def is_doctor(user):
    return user.is_authenticated and user.role == 'DOCTOR'

def is_patient(user):
    return user.is_authenticated and user.role == 'PATIENT'

def is_doctor_or_patient(user):
    return user.is_authenticated and (user.role == 'DOCTOR' or user.role == 'PATIENT')

# Views
def home(request):
    return render(request, 'core/home.html')

def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard_redirect')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'core/login.html', {'form': form})

def register_patient(request):
    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Registration successful. Please login.")
            return redirect('login')
    else:
        form = PatientRegistrationForm()
    return render(request, 'core/register.html', {'form': form})

def user_logout(request):
    logout(request)
    return redirect('home')

@login_required
def dashboard_redirect(request):
    if request.user.role == 'ADMIN':
        return redirect('admin_dashboard')
    elif request.user.role == 'DOCTOR':
        return redirect('doctor_dashboard')
    else:
        return redirect('patient_dashboard')

# Patient Dashboard
@login_required
@user_passes_test(is_patient)
def patient_dashboard(request):
    from datetime import date
    now = timezone.now()
    upcoming_appointments = Appointment.objects.filter(patient=request.user, appointment_date__gte=now).order_by('appointment_date')
    past_appointments     = Appointment.objects.filter(patient=request.user, appointment_date__lt=now).order_by('-appointment_date')
    last_record           = MedicalRecord.objects.filter(patient=request.user).order_by('-updated_at').first()

    # Calculate age from DOB
    profile = getattr(request.user, 'patient_profile', None)
    age = None
    if profile and profile.dob:
        today = date.today()
        age = today.year - profile.dob.year - (
            (today.month, today.day) < (profile.dob.month, profile.dob.day)
        )

    return render(request, 'core/patient_dashboard.html', {
        'upcoming_appointments': upcoming_appointments,
        'past_appointments': past_appointments,
        'last_record': last_record,
        'age': age,
        'profile': profile,
    })

@login_required
@user_passes_test(is_patient)
def book_appointment(request):
    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            try:
                appointment = form.save(commit=False)
                appointment.patient = request.user
                appointment.save()
                messages.success(request, "Appointment booked successfully.")
                return redirect('patient_dashboard')
            except IntegrityError:
                form.add_error(None, "This time slot was just booked by someone else. Please choose another one.")
    else:
        form = AppointmentForm()
    return render(request, 'core/book_appointment.html', {'form': form})

@login_required
@user_passes_test(is_patient)
def get_booked_slots(request):
    doctor_id = request.GET.get('doctor_id')
    date = request.GET.get('date')
    if doctor_id and date:
        booked_slots = Appointment.objects.filter(doctor_id=doctor_id, appointment_date=date).values_list('time_slot', flat=True)
        return JsonResponse({'booked_slots': list(booked_slots)})
    return JsonResponse({'booked_slots': []})

@login_required
@user_passes_test(is_patient)
def patient_appointments(request):
    appointments = Appointment.objects.filter(patient=request.user).order_by('-appointment_date')
    return render(request, 'core/patient_appointments.html', {'appointments': appointments})

@login_required
@user_passes_test(is_patient)
def medical_history(request):
    records = MedicalRecord.objects.filter(patient=request.user).order_by('-updated_at')
    return render(request, 'core/medical_history.html', {'records': records})

@login_required
@user_passes_test(is_patient)
def patient_edit_profile(request):
    profile = get_object_or_404(PatientProfile, user=request.user)
    if request.method == 'POST':
        form = PatientSelfEditForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name  = form.cleaned_data['last_name']
            request.user.username   = form.cleaned_data['username']
            request.user.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('patient_dashboard')
    else:
        form = PatientSelfEditForm(instance=profile, user=request.user)
    return render(request, 'core/patient_edit_profile.html', {'form': form})

@login_required
@user_passes_test(is_patient)
def patient_change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('patient_dashboard')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'core/patient_change_password.html', {'form': form})

# Doctor Dashboard
@login_required
@user_passes_test(is_doctor)
def doctor_dashboard(request):
    today = timezone.now().date()
    todays_appointments = Appointment.objects.filter(doctor=request.user, appointment_date=today).order_by('appointment_date', 'time_slot')
    total_patients_handled = MedicalRecord.objects.filter(updated_by=request.user).values('patient').distinct().count()
    all_patients = CustomUser.objects.filter(role='PATIENT').order_by('first_name')

    # Chart data: last 7 days
    chart_labels = []
    chart_patients = []
    chart_appointments = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        chart_labels.append(day.strftime('%a %d'))
        # Unique patients this doctor added/updated records for on that day
        chart_patients.append(
            MedicalRecord.objects.filter(updated_by=request.user, updated_at__date=day)
            .values('patient').distinct().count()
        )
        # Appointments this doctor had on that day
        chart_appointments.append(
            Appointment.objects.filter(doctor=request.user, appointment_date=day).count()
        )

    return render(request, 'core/doctor_dashboard.html', {
        'todays_appointments': todays_appointments,
        'total_patients': total_patients_handled,
        'all_patients': all_patients,
        'chart_labels': chart_labels,
        'chart_patients': chart_patients,
        'chart_appointments': chart_appointments,
        'todays_appt_count': todays_appointments.count(),
    })

@login_required
@user_passes_test(is_doctor)
def doctor_edit_profile(request):
    if request.method == 'POST':
        form = DoctorProfileUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('doctor_dashboard')
    else:
        form = DoctorProfileUpdateForm(instance=request.user)
    return render(request, 'core/doctor_edit_profile.html', {'form': form})

@login_required
@user_passes_test(is_doctor)
def doctor_change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Important to keep the user logged in
            messages.success(request, 'Your password was successfully updated!')
            return redirect('doctor_dashboard')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'core/doctor_change_password.html', {'form': form})

@login_required
@user_passes_test(is_doctor)
def manage_appointments(request):
    appointments = Appointment.objects.filter(doctor=request.user).order_by('-appointment_date')
    return render(request, 'core/manage_appointments.html', {'appointments': appointments})

@login_required
@user_passes_test(is_doctor)
def update_appointment_status(request, pk, status):
    appointment = get_object_or_404(Appointment, pk=pk, doctor=request.user)
    if status in ['Approved', 'Rejected']:
        appointment.status = status
        appointment.save()
        messages.success(request, f"Appointment {status.lower()} successfully.")
    return redirect('manage_appointments')

@login_required
@user_passes_test(is_doctor)
def add_medical_record(request, patient_id):
    patient = get_object_or_404(CustomUser, pk=patient_id, role='PATIENT')
    if request.method == 'POST':
        form = MedicalRecordForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.patient = patient
            record.updated_by = request.user
            record.save()
            messages.success(request, "Medical record updated successfully.")
            return redirect('doctor_dashboard')
    else:
        last_record = MedicalRecord.objects.filter(patient=patient).order_by('-updated_at').first()
        initial_data = {}
        if last_record:
            initial_data = {
                'diagnosis': last_record.diagnosis,
                'notes': last_record.notes
            }
        form = MedicalRecordForm(initial=initial_data)
    return render(request, 'core/add_medical_record.html', {'form': form, 'patient': patient})

@login_required
@user_passes_test(is_doctor)
def delete_patient(request, patient_id):
    if request.method == 'POST':
        patient = get_object_or_404(CustomUser, pk=patient_id, role='PATIENT')
        patient_name = patient.get_full_name() or patient.username
        patient.delete()  # Cascades to PatientProfile, Appointments, MedicalRecords
        messages.success(request, f"Patient '{patient_name}' and all associated data have been permanently deleted.")
    return redirect('doctor_dashboard')

@login_required
@user_passes_test(is_doctor)
def update_patient_profile(request, patient_id):
    patient = get_object_or_404(CustomUser, pk=patient_id, role='PATIENT')
    profile  = get_object_or_404(PatientProfile, user=patient)
    if request.method == 'POST':
        form = PatientProfileUpdateForm(request.POST, instance=profile, user=patient)
        if form.is_valid():
            # Save profile fields
            form.save()
            # Save user fields
            patient.first_name = form.cleaned_data['first_name']
            patient.last_name  = form.cleaned_data['last_name']
            patient.email      = form.cleaned_data['email']
            patient.save()
            messages.success(request, f"Profile for {patient.get_full_name()} updated successfully.")
            return redirect('doctor_dashboard')
    else:
        form = PatientProfileUpdateForm(instance=profile, user=patient)
    return render(request, 'core/update_patient_profile.html', {'form': form, 'patient': patient})

@login_required
@user_passes_test(is_doctor_or_patient)
def generate_prescription(request, record_id):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

    record = get_object_or_404(MedicalRecord, pk=record_id)

    # Security: patients can only download their own records
    if request.user.role == 'PATIENT' and record.patient != request.user:
        return HttpResponseForbidden("Access Denied.")

    patient_name = record.patient.get_full_name() or record.patient.username
    doctor_name  = record.updated_by.get_full_name() if record.updated_by else 'System'
    record_date  = record.updated_at.strftime('%B %d, %Y')

    # Build into a fresh BytesIO buffer
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=inch, leftMargin=inch,
        topMargin=inch,  bottomMargin=inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('SC_Title', parent=styles['Title'],
        fontSize=22, textColor=colors.HexColor('#1565c0'), alignment=1, spaceAfter=2)
    sub_style   = ParagraphStyle('SC_Sub', parent=styles['Normal'],
        fontSize=10, textColor=colors.grey, alignment=1, spaceAfter=4)
    head_style  = ParagraphStyle('SC_Head', parent=styles['Normal'],
        fontSize=12, fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1565c0'), spaceBefore=12, spaceAfter=4)
    body_style  = ParagraphStyle('SC_Body', parent=styles['Normal'],
        fontSize=11, leading=17, spaceAfter=6)

    story = []

    # ---- Header ----
    story.append(Paragraph("SERENITY CARE", title_style))
    story.append(Paragraph("Compassionate Palliative Care Management System", sub_style))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#1565c0')))
    story.append(Spacer(1, 12))

    # ---- Patient Info ----
    story.append(Paragraph("Patient Information", head_style))
    story.append(Paragraph(f"<b>Patient Name:</b>  {patient_name}", body_style))
    story.append(Paragraph(f"<b>Date Issued:</b>   {record_date}", body_style))
    story.append(Paragraph(f"<b>Attending Doctor:</b>  Dr. {doctor_name}", body_style))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))

    # ---- Diagnosis ----
    story.append(Paragraph("Diagnosis", head_style))
    story.append(Paragraph(record.diagnosis.replace('\n', '<br/>'), body_style))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))

    # ---- Medicines & Instructions ----
    story.append(Paragraph("Medicines &amp; Instructions", head_style))
    story.append(Paragraph(record.notes.replace('\n', '<br/>'), body_style))
    story.append(Spacer(1, 24))

    # ---- Footer ----
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1565c0')))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        f"<b>Doctor:</b> Dr. {doctor_name} &nbsp;&nbsp;&nbsp;&nbsp; "
        f"<b>Signature:</b> ________________",
        body_style
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "<i>This is a computer-generated document from Serenity Care System.</i>",
        sub_style
    ))

    # Build — finalises and writes all bytes to buffer
    doc.build(story)

    # Read bytes AFTER build() has completed
    pdf_bytes = buffer.getvalue()
    buffer.close()

    patient_slug = patient_name.replace(' ', '_')
    filename = f"Prescription_{patient_slug}_{record.updated_at.strftime('%Y%m%d')}.pdf"

    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response['Content-Length'] = str(len(pdf_bytes))
    return response


# Admin Dashboard
@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    total_patients = CustomUser.objects.filter(role='PATIENT').count()
    total_doctors = CustomUser.objects.filter(role='DOCTOR').count()
    pending_appointments_count = Appointment.objects.filter(status='Pending').count()
    
    # Chart Data Preparation
    today = timezone.now().date()
    labels = []
    reg_counts = []
    appt_approved = []
    appt_pending = []
    appt_rejected = []
    
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        labels.append(day.strftime('%b %d'))
        
        # Daily registrations
        reg_counts.append(CustomUser.objects.filter(role='PATIENT', date_joined__date=day).count())
        
        # Daily appointments by status
        appt_approved.append(Appointment.objects.filter(status='Approved', appointment_date=day).count())
        appt_pending.append(Appointment.objects.filter(status='Pending', appointment_date=day).count())
        appt_rejected.append(Appointment.objects.filter(status='Rejected', appointment_date=day).count())
        
    pie_data = [
        Appointment.objects.filter(status='Approved').count(),
        Appointment.objects.filter(status='Pending').count(),
        Appointment.objects.filter(status='Rejected').count(),
    ]
    
    context = {
        'total_patients': total_patients,
        'total_doctors': total_doctors,
        'pending_appointments': pending_appointments_count,
        'labels': labels,
        'reg_counts': reg_counts,
        'appt_approved': appt_approved,
        'appt_pending': appt_pending,
        'appt_rejected': appt_rejected,
        'pie_data': pie_data,
    }
    return render(request, 'core/admin_dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def admin_edit_profile(request):
    if request.method == 'POST':
        form = AdminProfileUpdateForm(request.POST, instance=request.user, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('admin_dashboard')
    else:
        form = AdminProfileUpdateForm(instance=request.user, user=request.user)
    return render(request, 'core/admin_edit_profile.html', {'form': form})

@login_required
@user_passes_test(is_admin)
def admin_change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'core/admin_change_password.html', {'form': form})

@login_required
@user_passes_test(is_admin)
def manage_doctors(request):
    doctors = CustomUser.objects.filter(role='DOCTOR')
    if request.method == 'POST':
        form = DoctorRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Doctor account created successfully.")
            return redirect('manage_doctors')
    else:
        form = DoctorRegistrationForm()
    return render(request, 'core/manage_doctors.html', {'doctors': doctors, 'form': form})

@login_required
@user_passes_test(is_admin)
def delete_doctor(request, doctor_id):
    if request.method == 'POST':
        doctor = get_object_or_404(CustomUser, pk=doctor_id, role='DOCTOR')
        doctor_name = doctor.get_full_name() or doctor.username
        doctor.delete()
        messages.success(request, f"Dr. {doctor_name} has been permanently deleted.")
    return redirect('manage_doctors')

@login_required
@user_passes_test(is_admin)
def export_patients(request):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="patients_data.csv"'
    
    # Add BOM for Excel compatibility
    response.write(u'\ufeff'.encode('utf8'))
    
    writer = csv.writer(response)
    writer.writerow([
        'Username', 'Full Name', 'Email', 'DOB', 'Gender', 'Phone', 
        'Emergency Contact', 'House Name', 'Place', 'Panchayath', 
        'Ward Number', 'Pincode', 'Category'
    ])
    
    patients = PatientProfile.objects.select_related('user').all()
    for profile in patients:
        writer.writerow([
            profile.user.username,
            profile.user.get_full_name(),
            profile.user.email,
            profile.dob,
            profile.gender,
            profile.phone,
            profile.emergency_contact,
            profile.house_name,
            profile.place,
            profile.panchayath,
            profile.ward_number,
            profile.pincode,
            profile.category
        ])
    return response
