from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_patient, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('dashboard/redirect/', views.dashboard_redirect, name='dashboard_redirect'),
    
    # Patient
    path('dashboard/patient/', views.patient_dashboard, name='patient_dashboard'),
    path('book-appointment/', views.book_appointment, name='book_appointment'),
    path('api/booked-slots/', views.get_booked_slots, name='get_booked_slots'),
    path('my-appointments/', views.patient_appointments, name='patient_appointments'),
    path('medical-history/', views.medical_history, name='medical_history'),
    path('edit-profile/', views.patient_edit_profile, name='patient_edit_profile'),
    path('change-password/', views.patient_change_password, name='patient_change_password'),
    
    # Doctor
    path('dashboard/doctor/', views.doctor_dashboard, name='doctor_dashboard'),
    path('doctor/edit-profile/', views.doctor_edit_profile, name='doctor_edit_profile'),
    path('doctor/change-password/', views.doctor_change_password, name='doctor_change_password'),
    path('manage-appointments/', views.manage_appointments, name='manage_appointments'),
    path('appointment/<int:pk>/status/<str:status>/', views.update_appointment_status, name='update_appointment_status'),
    path('add-record/<int:patient_id>/', views.add_medical_record, name='add_medical_record'),
    path('prescription/<int:record_id>/', views.generate_prescription, name='generate_prescription'),
    path('delete-patient/<int:patient_id>/', views.delete_patient, name='delete_patient'),
    path('update-profile/<int:patient_id>/', views.update_patient_profile, name='update_patient_profile'),
    
    # Admin
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/admin/edit-profile/', views.admin_edit_profile, name='admin_edit_profile'),
    path('dashboard/admin/change-password/', views.admin_change_password, name='admin_change_password'),
    path('manage-doctors/', views.manage_doctors, name='manage_doctors'),
    path('export-patients/', views.export_patients, name='export_patients'),
]
