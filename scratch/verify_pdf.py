import os
import django
import io
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_care.settings')
django.setup()

from core.models import MedicalRecord

def test_pdf_generation():
    record = MedicalRecord.objects.first()
    if not record:
        print("No medical record found in database.")
        return

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    # Header
    p.setFont("Helvetica-Bold", 24)
    p.drawCentredString(width/2, height - 1*inch, "SERENITY CARE")
    p.setFont("Helvetica", 12)
    p.drawCentredString(width/2, height - 1.3*inch, "Compassionate Palliative Care Management System")
    p.line(1*inch, height - 1.5*inch, width - 1*inch, height - 1.5*inch)

    # Patient Info
    p.setFont("Helvetica-Bold", 12)
    p.drawString(1*inch, height - 2*inch, f"Patient Name: {record.patient.get_full_name() or record.patient.username}")
    p.drawString(1*inch, height - 2.2*inch, f"Date: {record.updated_at.strftime('%Y-%m-%d')}")
    
    # Diagnosis
    p.drawString(1*inch, height - 2.7*inch, "Diagnosis:")
    p.setFont("Helvetica", 12)
    diag_text = p.beginText(1.2*inch, height - 2.9*inch)
    diag_text.setFont("Helvetica", 12)
    diag_text.textLines(record.diagnosis)
    p.drawText(diag_text)

    diag_lines = record.diagnosis.count('\n') + 1
    notes_y = height - (2.9 + 0.2 * diag_lines + 0.3) * inch

    # Instructions/Notes
    p.setFont("Helvetica-Bold", 12)
    p.drawString(1*inch, notes_y, "Medicines & Instructions:")
    
    notes_text = p.beginText(1.2*inch, notes_y - 0.2*inch)
    notes_text.setFont("Helvetica", 12)
    notes_text.textLines(record.notes)
    p.drawText(notes_text)

    p.line(1*inch, 2*inch, width - 1*inch, 2*inch)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(1*inch, 1.7*inch, "Doctor: Test Doctor")

    p.showPage()
    p.save()

    pdf_data = buffer.getvalue()
    buffer.close()

    print(f"PDF size: {len(pdf_data)} bytes")
    if pdf_data.startswith(b'%PDF-'):
        print("Success: Valid PDF header found.")
    else:
        print("Failure: Invalid PDF header.")

if __name__ == '__main__':
    test_pdf_generation()
