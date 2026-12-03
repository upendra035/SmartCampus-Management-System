"""Staff-only Excel template downloads and validated bulk imports."""
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from io import BytesIO

from openpyxl import Workbook, load_workbook
from django.contrib import messages
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import redirect

from .models import Student, Faculty, Department, Attendance, FacultyAttendance, Parent, Book, Examination, ExamResult, Fee, Timetable

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# Friendly Excel labels mapped to the department names used in the DB.
DEPARTMENT_ALIASES = {
    "computer science": "CSE", "computer science and engineering": "CSE", "cse": "CSE",
    "electronics": "ECE", "electronics and communication": "ECE", "electronics and communication engineering": "ECE", "ece": "ECE",
    "electrical": "EEE", "electrical and electronics": "EEE", "electrical and electronics engineering": "EEE", "eee": "EEE",
    "mechanical": "MECH", "mechanical engineering": "MECH", "mech": "MECH",
    "civil": "CIVIL", "civil engineering": "CIVIL",
    "information technology": "IT", "it": "IT",
    "artificial intelligence and machine learning": "AIML", "artificial intelligence & machine learning": "AIML", "aiml": "AIML",
    "data science": "DS", "ds": "DS", "mca": "MCA", "mba": "MBA",
}

def _norm(value):
    return " ".join(str(value or "").strip().casefold().split())

def _email_valid(value):
    try:
        validate_email(value)
        return True
    except ValidationError:
        return False

def _department_name(value):
    raw = str(value or "").strip()
    if not raw:
        return None
    existing = {d.name.casefold(): d.name for d in Department.objects.all()}
    if raw.casefold() in existing:
        return existing[raw.casefold()]
    alias = DEPARTMENT_ALIASES.get(_norm(raw))
    if alias and alias.casefold() in existing:
        return existing[alias.casefold()]
    # Alias codes are not assumed to exist; match the alias target case-insensitively.
    return None

def _download_template(filename, sheet, headers, sample=None):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(headers)
    if sample:
        ws.append(sample)
    bio = BytesIO()
    wb.save(bio)
    response = HttpResponse(bio.getvalue(), content_type=XLSX_MIME)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response

@staff_member_required
def download_student_template(request):
    return _download_template("student_template.xlsx", "Students", ["student_id", "full_name", "email", "department", "phone", "year"])

@staff_member_required
def download_faculty_template(request):
    return _download_template("faculty_template.xlsx", "Faculty", ["faculty_id", "full_name", "email", "department", "phone", "subject", "qualification"])

@staff_member_required
def download_student_attendance_template(request):
    return _download_template("student_attendance_template.xlsx", "StudentAttendance", ["student_id", "date", "status", "remarks"])

@staff_member_required
def download_faculty_attendance_template(request):
    return _download_template("faculty_attendance_template.xlsx", "FacultyAttendance", ["faculty_id", "date", "status", "remarks"])

@staff_member_required
def download_parent_template(request):
    return _download_template("parent_template.xlsx", "Parents", ["full_name", "email", "phone", "student_id", "relationship"])

@staff_member_required
def download_book_template(request):
    return _download_template("book_template.xlsx", "Books", ["book_id", "title", "author", "category", "publisher", "total_copies"])

def _read_xlsx(upload):
    if not upload.name.lower().endswith(".xlsx"):
        raise ValueError("Please upload an .xlsx Excel file.")
    wb = load_workbook(upload, read_only=True, data_only=True)
    ws = wb.active
    return ws.iter_rows(min_row=2, values_only=True)

def _row_blank(row):
    return not any(value is not None and str(value).strip() for value in row)

def _date_value(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value or "").strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError("Date format invalid; use YYYY-MM-DD or DD-MM-YYYY.")

@staff_member_required
def bulk_upload_students(request):
    if request.method != "POST":
        return redirect("bulk_upload_page")
    upload = request.FILES.get("upload_file")
    if not upload:
        messages.error(request, "Please select an Excel file.")
        return redirect("bulk_upload_page")
    errors, imported = [], 0
    ids_seen, emails_seen = set(), set()
    try:
        rows = _read_xlsx(upload)
        with transaction.atomic():
            for row_num, row in enumerate(rows, start=2):
                row = tuple(row) + (None,) * max(0, 6 - len(row))
                if _row_blank(row):
                    continue
                student_id, full_name, email, department, phone, year = row[:6]
                student_id, email = str(student_id or "").strip(), str(email or "").strip().lower()
                full_name = str(full_name or "").strip()
                department_db = _department_name(department)
                try:
                    year_value = int(year)
                    if year_value not in range(1, 7):
                        raise ValueError
                except (TypeError, ValueError):
                    year_value = None
                if not all([student_id, full_name, email, department, year_value]):
                    errors.append(f"Row {row_num}: Required fields missing or year invalid."); continue
                if not _email_valid(email):
                    errors.append(f"Row {row_num}: Invalid email address: {email}."); continue
                if student_id.casefold() in ids_seen:
                    errors.append(f"Row {row_num}: Duplicate student ID in this Excel file: {student_id}."); continue
                if email.casefold() in emails_seen:
                    errors.append(f"Row {row_num}: Duplicate email in this Excel file: {email}."); continue
                ids_seen.add(student_id.casefold()); emails_seen.add(email.casefold())
                if Student.objects.filter(student_id__iexact=student_id).exists():
                    errors.append(f"Row {row_num}: Student ID {student_id} already exists."); continue
                if Student.objects.filter(email__iexact=email).exists():
                    errors.append(f"Row {row_num}: Email {email} already exists."); continue
                if not department_db:
                    errors.append(f"Row {row_num}: Department '{department}' not found. Use a department in the Admin list (aliases like Computer Science→CSE, Electronics→ECE, Mechanical→MECH are supported)."); continue
                Student.objects.create(student_id=student_id, full_name=full_name, email=email, department=department_db, phone=str(phone or "").strip(), year=year_value)
                imported += 1
    except Exception as exc:
        messages.error(request, f"Excel upload error: {exc}")
        return redirect("bulk_upload_page")
    messages.success(request, f"{imported} students imported successfully.")
    if errors:
        messages.warning(request, f"{len(errors)} rows skipped due to errors.")
        for error in errors[:40]: messages.error(request, error)
        if len(errors) > 40: messages.error(request, f"{len(errors)-40} additional errors omitted from page display.")
    return redirect("bulk_upload_page")

@staff_member_required
def bulk_upload_faculty(request):
    if request.method != "POST":
        return redirect("bulk_upload_page")
    upload = request.FILES.get("upload_file")
    if not upload:
        messages.error(request, "Please select an Excel file."); return redirect("bulk_upload_page")
    errors, imported = [], 0
    ids_seen, emails_seen = set(), set()
    try:
        rows = _read_xlsx(upload)
        with transaction.atomic():
            for row_num, row in enumerate(rows, start=2):
                row = tuple(row) + (None,) * max(0, 7-len(row))
                if _row_blank(row): continue
                faculty_id, full_name, email, department, phone, subject, qualification = row[:7]
                faculty_id, email = str(faculty_id or "").strip(), str(email or "").strip().lower()
                full_name = str(full_name or "").strip(); department_db = _department_name(department)
                if not all([faculty_id, full_name, email, department, subject, qualification]):
                    errors.append(f"Row {row_num}: Required fields missing."); continue
                if not _email_valid(email):
                    errors.append(f"Row {row_num}: Invalid email address: {email}."); continue
                if faculty_id.casefold() in ids_seen:
                    errors.append(f"Row {row_num}: Duplicate faculty ID in this Excel file: {faculty_id}."); continue
                if email.casefold() in emails_seen:
                    errors.append(f"Row {row_num}: Duplicate email in this Excel file: {email}."); continue
                ids_seen.add(faculty_id.casefold()); emails_seen.add(email.casefold())
                if Faculty.objects.filter(faculty_id__iexact=faculty_id).exists():
                    errors.append(f"Row {row_num}: Faculty ID {faculty_id} already exists."); continue
                if Faculty.objects.filter(email__iexact=email).exists():
                    errors.append(f"Row {row_num}: Email {email} already exists."); continue
                if not department_db:
                    errors.append(f"Row {row_num}: Department '{department}' not found. Friendly aliases are supported (Computer Science→CSE, Electronics→ECE, Mechanical→MECH)."); continue
                Faculty.objects.create(faculty_id=faculty_id, full_name=full_name, email=email, department=department_db, phone=str(phone or "").strip(), subject=str(subject or "").strip(), qualification=str(qualification or "").strip())
                imported += 1
    except Exception as exc:
        messages.error(request, f"Excel upload error: {exc}"); return redirect("bulk_upload_page")
    messages.success(request, f"{imported} faculty imported successfully.")
    if errors:
        messages.warning(request, f"{len(errors)} rows skipped due to errors.")
        for error in errors[:40]: messages.error(request, error)
        if len(errors) > 40: messages.error(request, f"{len(errors)-40} additional errors omitted from page display.")
    return redirect("bulk_upload_page")

@staff_member_required
def bulk_upload_parents(request):
    if request.method != "POST": return redirect("bulk_upload_page")
    upload = request.FILES.get("upload_file")
    if not upload:
        messages.error(request, "Please select an Excel file."); return redirect("bulk_upload_page")
    errors, imported = [], 0; seen_emails=set()
    try:
        rows=_read_xlsx(upload)
        with transaction.atomic():
            for row_num,row in enumerate(rows,start=2):
                row=tuple(row)+(None,)*(5-len(row))
                if _row_blank(row): continue
                full_name,email,phone,student_id,relationship=row[:5]
                full_name=str(full_name or '').strip(); email=str(email or '').strip().lower(); student_id=str(student_id or '').strip(); relationship=str(relationship or '').strip()
                if not all([full_name,email,student_id,relationship]): errors.append(f"Row {row_num}: Full name, email, student ID and relationship are required."); continue
                if not _email_valid(email): errors.append(f"Row {row_num}: Invalid email address: {email}."); continue
                if relationship not in ['Father','Mother','Guardian']: errors.append(f"Row {row_num}: Relationship must be Father, Mother or Guardian."); continue
                if email in seen_emails: errors.append(f"Row {row_num}: Duplicate parent email in workbook: {email}."); continue
                seen_emails.add(email)
                if Parent.objects.filter(email__iexact=email).exists(): errors.append(f"Row {row_num}: Parent email {email} already exists."); continue
                student=Student.objects.filter(student_id__iexact=student_id).first()
                if not student: errors.append(f"Row {row_num}: Student ID {student_id} not found."); continue
                Parent.objects.create(full_name=full_name,email=email,phone=str(phone or '').strip(),student=student,relationship=relationship)
                imported+=1
    except Exception as exc:
        messages.error(request,f"Excel upload error: {exc}"); return redirect("bulk_upload_page")
    messages.success(request,f"{imported} parents imported. Imported parent accounts still need staff Set Up Login.")
    if errors:
        messages.warning(request,f"{len(errors)} rows skipped due to errors.")
        for error in errors[:40]: messages.error(request,error)
    return redirect("bulk_upload_page")

@staff_member_required
def bulk_upload_books(request):
    if request.method != "POST": return redirect("bulk_upload_page")
    upload=request.FILES.get("upload_file")
    if not upload:
        messages.error(request,"Please select an Excel file."); return redirect("bulk_upload_page")
    errors,imported= [],0; seen_ids=set()
    try:
        rows=_read_xlsx(upload)
        with transaction.atomic():
            for row_num,row in enumerate(rows,start=2):
                row=tuple(row)+(None,)*(6-len(row))
                if _row_blank(row): continue
                book_id,title,author,category,publisher,copies=row[:6]
                book_id=str(book_id or '').strip(); title=str(title or '').strip(); author=str(author or '').strip(); category=str(category or '').strip()
                try: copies=int(copies)
                except (TypeError,ValueError): copies=0
                if not all([book_id,title,author,category]) or copies<1: errors.append(f"Row {row_num}: Required fields missing or total copies must be at least 1."); continue
                if book_id.casefold() in seen_ids: errors.append(f"Row {row_num}: Duplicate book ID in workbook: {book_id}."); continue
                seen_ids.add(book_id.casefold())
                if Book.objects.filter(book_id__iexact=book_id).exists(): errors.append(f"Row {row_num}: Book ID {book_id} already exists."); continue
                Book.objects.create(book_id=book_id,title=title,author=author,category=category,publisher=str(publisher or '').strip(),total_copies=copies,available_copies=copies)
                imported+=1
    except Exception as exc:
        messages.error(request,f"Excel upload error: {exc}"); return redirect("bulk_upload_page")
    messages.success(request,f"{imported} books imported successfully.")
    if errors:
        messages.warning(request,f"{len(errors)} rows skipped due to errors.")
        for error in errors[:40]: messages.error(request,error)
    return redirect("bulk_upload_page")

@staff_member_required
def bulk_upload_student_attendance(request):
    if request.method != "POST": return redirect("bulk_upload_page")
    upload = request.FILES.get("upload_file")
    if not upload:
        messages.error(request, "Please select an Excel file."); return redirect("bulk_upload_page")
    errors, imported, updated = [], 0, 0
    seen = set()
    valid_status = {"present": "Present", "absent": "Absent", "late": "Late"}
    try:
        rows = _read_xlsx(upload)
        with transaction.atomic():
            for row_num, row in enumerate(rows, start=2):
                row = tuple(row)+(None,)*(4-len(row))
                if _row_blank(row): continue
                sid, raw_date, status, remarks = row[:4]
                sid = str(sid or "").strip(); status = str(status or "").strip().casefold()
                try: dt = _date_value(raw_date)
                except ValueError as exc: errors.append(f"Row {row_num}: {exc}"); continue
                student = Student.objects.filter(student_id__iexact=sid).first()
                if not student: errors.append(f"Row {row_num}: Student ID '{sid}' not found."); continue
                if status not in valid_status: errors.append(f"Row {row_num}: Status must be Present, Absent or Late."); continue
                key=(student.pk, dt)
                if key in seen: errors.append(f"Row {row_num}: Duplicate attendance row in workbook for {sid} on {dt}."); continue
                seen.add(key)
                obj, created = Attendance.objects.update_or_create(student=student, date=dt, defaults={"status":valid_status[status], "remarks":str(remarks or "").strip()})
                if created: imported += 1
                else: updated += 1
    except Exception as exc:
        messages.error(request, f"Excel upload error: {exc}"); return redirect("bulk_upload_page")
    messages.success(request, f"Student attendance processed: {imported} created, {updated} updated.")
    if errors:
        messages.warning(request, f"{len(errors)} attendance rows skipped.")
        for error in errors[:40]: messages.error(request,error)
    return redirect("bulk_upload_page")

@staff_member_required
def bulk_upload_faculty_attendance(request):
    if request.method != "POST": return redirect("bulk_upload_page")
    upload = request.FILES.get("upload_file")
    if not upload:
        messages.error(request, "Please select an Excel file."); return redirect("bulk_upload_page")
    errors, imported, updated = [], 0, 0
    seen=set(); valid_status={"present":"Present", "absent":"Absent", "late":"Late"}
    try:
        rows = _read_xlsx(upload)
        with transaction.atomic():
            for row_num,row in enumerate(rows,start=2):
                row=tuple(row)+(None,)*(4-len(row))
                if _row_blank(row): continue
                fid,raw_date,status,remarks=row[:4]
                fid=str(fid or "").strip(); status=str(status or "").strip().casefold()
                try: dt=_date_value(raw_date)
                except ValueError as exc: errors.append(f"Row {row_num}: {exc}"); continue
                faculty=Faculty.objects.filter(faculty_id__iexact=fid).first()
                if not faculty: errors.append(f"Row {row_num}: Faculty ID '{fid}' not found."); continue
                if status not in valid_status: errors.append(f"Row {row_num}: Status must be Present, Absent or Late."); continue
                key=(faculty.pk,dt)
                if key in seen: errors.append(f"Row {row_num}: Duplicate attendance row in workbook for {fid} on {dt}."); continue
                seen.add(key)
                obj,created=FacultyAttendance.objects.update_or_create(faculty=faculty,date=dt,defaults={"status":valid_status[status],"remarks":str(remarks or "").strip()})
                if created: imported+=1
                else: updated+=1
    except Exception as exc:
        messages.error(request,f"Excel upload error: {exc}"); return redirect("bulk_upload_page")
    messages.success(request,f"Faculty attendance processed: {imported} created, {updated} updated.")
    if errors:
        messages.warning(request,f"{len(errors)} attendance rows skipped.")
        for error in errors[:40]: messages.error(request,error)
    return redirect("bulk_upload_page")


@staff_member_required
def download_exam_result_template(request):
    headers = ["student_id", "exam_name", "subject", "exam_date", "total_marks", "marks_obtained", "remarks"]
    return _download_template("exam_results_template.xlsx", "ExamResults", headers)


@staff_member_required
def bulk_upload_exam_results(request):
    if request.method != "POST":
        return redirect("bulk_upload_page")
    upload = request.FILES.get("upload_file")
    if not upload:
        messages.error(request, "Please select an Excel file.")
        return redirect("bulk_upload_page")
    errors, imported = [], 0
    seen = set()
    try:
        if not upload.name.lower().endswith(".xlsx"):
            raise ValueError("Please upload an .xlsx Excel file.")
        workbook = load_workbook(upload, read_only=True, data_only=True)
        worksheet = workbook.active
        header_values = next(worksheet.iter_rows(min_row=1, max_row=1, values_only=True), ())
        header_map = {_norm(value): index for index, value in enumerate(header_values) if value is not None}
        required_headers = ["student_id", "exam_name", "subject", "exam_date", "total_marks", "marks_obtained", "remarks"]
        missing_headers = [header for header in required_headers if header not in header_map]
        if missing_headers:
            raise ValueError("Missing Excel column(s): " + ", ".join(missing_headers))
        with transaction.atomic():
            for row_num, row in enumerate(worksheet.iter_rows(min_row=2, values_only=True), start=2):
                if _row_blank(row):
                    continue
                values = [row[header_map[name]] if header_map[name] < len(row) else None for name in required_headers]
                student_id, exam_name, subject, raw_date, raw_total, raw_marks, remarks = values
                student_id = str(student_id or "").strip()
                exam_name = str(exam_name or "").strip()
                subject = str(subject or "").strip()
                remarks = str(remarks or "").strip()
                if not all([student_id, exam_name, subject, raw_date is not None, raw_total is not None, raw_marks is not None]):
                    errors.append(f"Row {row_num}: student_id, exam_name, subject, exam_date, total_marks and marks_obtained are required.")
                    continue
                student = Student.objects.filter(student_id__iexact=student_id).first()
                if not student:
                    errors.append(f"Row {row_num}: Student ID '{student_id}' not found.")
                    continue
                try:
                    exam_date = _date_value(raw_date)
                    total_marks, marks = int(raw_total), int(raw_marks)
                    if total_marks < 1:
                        raise ValueError("total_marks must be at least 1.")
                    if marks < 0 or marks > total_marks:
                        raise ValueError(f"marks_obtained must be between 0 and {total_marks}.")
                except (ValueError, TypeError) as exc:
                    errors.append(f"Row {row_num}: Invalid date or marks: {exc}")
                    continue
                key = (student.pk, exam_name.casefold(), subject.casefold(), exam_date)
                if key in seen:
                    errors.append(f"Row {row_num}: Duplicate result row for {student_id}, {exam_name}, {subject}.")
                    continue
                seen.add(key)
                examination = Examination.objects.filter(exam_name__iexact=exam_name, subject__iexact=subject).first()
                if examination:
                    if examination.exam_date != exam_date or examination.total_marks != total_marks:
                        errors.append(f"Row {row_num}: Existing exam '{exam_name}' / '{subject}' has a different date or total_marks.")
                        continue
                else:
                    examination = Examination.objects.create(
                        exam_name=exam_name, subject=subject,
                        exam_date=exam_date, total_marks=total_marks
                    )
                if ExamResult.objects.filter(student=student, examination=examination).exists():
                    errors.append(f"Row {row_num}: Result already exists for student {student_id} and this examination; existing result was not changed.")
                    continue
                ExamResult.objects.create(
                    student=student, examination=examination,
                    marks_obtained=marks, remarks=remarks
                )
                imported += 1
    except Exception as exc:
        messages.error(request, f"Excel upload error: {exc}")
        return redirect("bulk_upload_page")
    messages.success(request, f"{imported} exam results imported successfully.")
    if errors:
        messages.warning(request, f"{len(errors)} rows skipped due to errors.")
        for error in errors[:40]:
            messages.error(request, error)
        if len(errors) > 40:
            messages.error(request, f"{len(errors)-40} additional errors omitted from page display.")
    return redirect("bulk_upload_page")


def _download_instruction_template(filename, sheet_name, headers, sample, instructions):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name
    ws.append(headers)
    ws.append(sample)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for cell in ws[1]:
        cell.font = cell.font.copy(bold=True, color="FFFFFF")
        cell.fill = cell.fill.copy(fill_type="solid", fgColor="173B57")
    info = wb.create_sheet("Instructions")
    info.append(["Smart Campus - " + sheet_name + " Import"])
    for line in instructions:
        info.append([line])
    info.column_dimensions["A"].width = 110
    for row in info.iter_rows():
        for cell in row:
            cell.alignment = cell.alignment.copy(wrap_text=True)
    bio = BytesIO()
    wb.save(bio)
    response = HttpResponse(bio.getvalue(), content_type=XLSX_MIME)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@staff_member_required
def download_fee_template(request):
    return _download_instruction_template(
        "fees_bulk_template.xlsx", "Fees",
        ["student_id", "total_amount", "paid_amount", "due_date", "payment_date", "payment_status"],
        ["STU001", 25000.00, 5000.00, "2026-12-31", "", "Partial"],
        ["Required columns: student_id, total_amount, due_date, payment_status.",
         "Optional columns: paid_amount (defaults to 0), payment_date (blank allowed).",
         "Dates must be YYYY-MM-DD. payment_status must be Paid, Partial, or Pending.",
         "Existing student ID or unique full name accepted. Duplicate student/amount/due-date records are skipped; no automatic payment updates.",
         "The existing Fee model has no fee_type field; do not add one to this workbook.",
         "paid_amount cannot exceed total_amount; amounts must be non-negative."])


@staff_member_required
def download_timetable_template(request):
    return _download_instruction_template(
        "timetable_bulk_template.xlsx", "Timetable",
        ["department", "year", "section", "subject", "faculty_id", "day", "start_time", "end_time", "room_number"],
        ["CSE", "1", "A", "Programming", "FAC001", "Monday", "09:00", "10:00", "B-101"],
        ["Required columns: department, year, section, subject, faculty_id, day, start_time, end_time, room_number.",
         "The existing model represents class as department + year + section; classroom is room_number.",
         "The model has no separate semester, class, classroom, or subject foreign-key models.",
         "Time format: HH:MM (24-hour). Days: Monday through Saturday.",
         "Department must exist; faculty_id accepts an existing ID or unique full name.",
         "Overlapping periods are rejected for the same faculty, room, or department/year/section."])


def _time_value(value):
    from datetime import time
    if isinstance(value, datetime):
        return value.time().replace(second=0, microsecond=0)
    if isinstance(value, time):
        return value.replace(second=0, microsecond=0)
    for fmt in ("%H:%M", "%H:%M:%S", "%I:%M %p"):
        try:
            return datetime.strptime(str(value or "").strip(), fmt).time()
        except ValueError:
            pass
    raise ValueError("Time must use HH:MM (24-hour) format.")


def _import_summary(request, title, imported, failed, skipped, duplicates, errors):
    request.session["bulk_upload_summary"] = {
        "title": title, "imported": imported, "failed": failed,
        "skipped": skipped, "duplicates": duplicates, "errors": errors[:100],
    }
    if failed or duplicates:
        messages.warning(request, f"{title}: {imported} imported, {failed} failed, {skipped} skipped, {duplicates} duplicates.")
    else:
        messages.success(request, f"{title}: {imported} records imported; {skipped} blank rows skipped.")


def _import_rows(upload, aliases, required):
    if not upload.name.lower().endswith(".xlsx"):
        raise ValueError("Please upload an .xlsx Excel file.")
    wb = load_workbook(upload, read_only=True, data_only=True)
    try:
        rows = wb.active.iter_rows(values_only=True)
        headers = next(rows, ())
        keys = [aliases.get(_norm(h).replace(" ", "_"), _norm(h).replace(" ", "_")) for h in headers]
        missing = set(required) - set(keys)
        if missing:
            raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
        nonempty = [k for k in keys if k]
        if len(nonempty) != len(set(nonempty)):
            raise ValueError("Duplicate column headers.")
        for row in rows:
            yield dict(zip(keys, row)) if not _row_blank(row) else None
    finally:
        wb.close()


def _resolve_person(model, id_field, value, label):
    value = str(value or "").strip()
    if not value:
        raise ValueError(f"{label} is required.")
    for field in (id_field, "full_name"):
        matches = list(model.objects.filter(**{field + "__iexact": value})[:2])
        if len(matches) > 1:
            raise ValueError(f"Ambiguous {label} '{value}'; use a unique ID.")
        if matches:
            return matches[0]
    raise ValueError(f"{label} '{value}' does not exist; import the master record first.")


@staff_member_required
def bulk_upload_fees(request):
    if request.method != "POST":
        return redirect("bulk_upload_page")
    upload = request.FILES.get("upload_file")
    if not upload:
        messages.error(request, "Please select an Excel file.")
        return redirect("bulk_upload_page")
    imported = failed = skipped = duplicates = 0
    errors, seen = [], set()
    try:
        rows = _import_rows(upload, {"student": "student_id", "student_name": "student_id"},
                            ("student_id", "total_amount", "due_date", "payment_status"))
        for row_num, row in enumerate(rows, start=2):
            if row is None:
                skipped += 1
                continue
            try:
                sid, total, paid, due, payment_date, status = (row.get(k) for k in
                    ("student_id", "total_amount", "paid_amount", "due_date", "payment_date", "payment_status"))
                student = _resolve_person(Student, "student_id", sid, "Student")
                total = Decimal(str(total))
                paid = Decimal(str(paid if paid not in (None, "") else 0))
                due = _date_value(due)
                payment_date = _date_value(payment_date) if payment_date not in (None, "") else None
                status = str(status or "").strip().title()
                if not total.is_finite() or not paid.is_finite() or total <= 0 or paid < 0 or paid > total or total > Decimal("99999999.99"):
                    raise ValueError("Amounts must be positive and paid_amount cannot exceed total_amount.")
                if total.as_tuple().exponent < -2 or paid.as_tuple().exponent < -2:
                    raise ValueError("Amounts may have at most two decimal places.")
                if status not in dict(Fee.PAYMENT_STATUS):
                    raise ValueError("payment_status must be Paid, Partial, or Pending.")
                expected = "Paid" if paid == total else "Pending" if paid == 0 else "Partial"
                if status != expected:
                    raise ValueError(f"Payment status must be {expected} for these amounts.")
                if row.get("balance_amount") not in (None, "") and Decimal(str(row["balance_amount"])) != total - paid:
                    raise ValueError("Balance amount must equal total minus paid.")
                key = (student.pk, total, due)
                if key in seen:
                    duplicates += 1
                    errors.append(f"Row {row_num}: Duplicate record within uploaded file.")
                    continue
                seen.add(key)
                if Fee.objects.filter(student=student, total_amount=total, due_date=due).exists():
                    duplicates += 1
                    errors.append(f"Row {row_num}: Matching fee record already exists.")
                    continue
                with transaction.atomic():
                    Fee.objects.create(student=student, total_amount=total, paid_amount=paid,
                                        due_date=due, payment_date=payment_date, payment_status=status)
                imported += 1
            except Exception as exc:
                failed += 1
                errors.append(f"Row {row_num}: {str(exc)}")
    except Exception as exc:
        failed += 1
        errors.append(f"Workbook: {str(exc)}")
    _import_summary(request, "Fees upload", imported, failed, skipped, duplicates, errors)
    return redirect("bulk_upload_page")


@staff_member_required
def bulk_upload_timetable(request):
    if request.method != "POST":
        return redirect("bulk_upload_page")
    upload = request.FILES.get("upload_file")
    if not upload:
        messages.error(request, "Please select an Excel file.")
        return redirect("bulk_upload_page")
    imported = failed = skipped = duplicates = 0
    errors, seen = [], set()
    valid_days = {v for v, _ in Timetable.DAY_CHOICES}
    try:
        fields = ("department", "year", "section", "subject", "faculty_id", "day", "start_time", "end_time", "room_number")
        rows = _import_rows(upload, {"faculty": "faculty_id", "faculty_name": "faculty_id", "room": "room_number"}, fields)
        for row_num, row in enumerate(rows, start=2):
            if row is None:
                skipped += 1
                continue
            try:
                dept, year, section, subject, faculty_id, day, start, end, room = (row[k] for k in fields)
                dept = str(dept or "").strip()
                department = _department_name(dept)
                if not department:
                    raise ValueError(f"Department '{dept}' does not match an existing Department.")
                year, section = str(year or "").strip(), str(section or "").strip()
                subject, room = str(subject or "").strip(), str(room or "").strip()
                faculty_id = str(faculty_id or "").strip()
                faculty = _resolve_person(Faculty, "faculty_id", faculty_id, "Faculty")
                day = str(day or "").strip().title()
                start, end = _time_value(start), _time_value(end)
                if not all([year, section, subject, room]) or day not in valid_days:
                    raise ValueError("Department/class/subject/day/classroom fields are required; day must be Monday-Saturday.")
                if start >= end:
                    raise ValueError("end_time must be later than start_time.")
                key = (department, year, section, subject, faculty.pk, day, start, end, room)
                if key in seen:
                    duplicates += 1
                    errors.append(f"Row {row_num}: Duplicate timetable row in uploaded file.")
                    continue
                seen.add(key)
                qs = Timetable.objects.filter(day=day, start_time__lt=end, end_time__gt=start)
                if qs.filter(department__iexact=department, year__iexact=year, section__iexact=section,
                             subject__iexact=subject, faculty=faculty, start_time=start, end_time=end,
                             room_number__iexact=room).exists():
                    duplicates += 1
                    errors.append(f"Row {row_num}: Matching timetable already exists.")
                    continue
                conflicts = []
                if qs.filter(faculty=faculty).exists(): conflicts.append("faculty already has an overlapping class")
                if qs.filter(room_number__iexact=room).exists(): conflicts.append("classroom is already booked")
                if qs.filter(department__iexact=department, year__iexact=year, section__iexact=section).exists():
                    conflicts.append("class already has another subject")
                if conflicts:
                    raise ValueError("Timetable conflict: " + "; ".join(conflicts) + ".")
                with transaction.atomic():
                    Timetable.objects.create(department=department, year=year, section=section,
                        subject=subject, faculty=faculty, day=day, start_time=start,
                        end_time=end, room_number=room)
                imported += 1
            except Exception as exc:
                failed += 1
                errors.append(f"Row {row_num}: {str(exc)}")
    except Exception as exc:
        failed += 1
        errors.append(f"Workbook: {str(exc)}")
    _import_summary(request, "Timetable upload", imported, failed, skipped, duplicates, errors)
    return redirect("bulk_upload_page")
