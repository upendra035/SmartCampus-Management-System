from decimal import Decimal
import re

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import LeaveRequestForm
from .models import (
    Attendance, Book, BookIssue, ExamResult, Examination, Faculty,
    FacultyAttendance, Fee, LeaveRequest, Notification, Parent, Student,
    Timetable,
)


def group_results_by_exam_category(results):
    """Return results grouped into Mid, Semester and Other exam categories."""
    grouped = {'Mid Examinations': [], 'Semester Examinations': [], 'Other Examinations': []}
    for result in results:
        exam_name = (result.examination.exam_name or '').lower()
        if 'mid' in exam_name or 'internal' in exam_name or re.search(r'\bia\b', exam_name):
            grouped['Mid Examinations'].append(result)
        elif 'semester' in exam_name or 'endsem' in exam_name or 'final' in exam_name or exam_name.startswith('sem') or re.search(r'\bsem\b', exam_name):
            grouped['Semester Examinations'].append(result)
        else:
            grouped['Other Examinations'].append(result)
    return {label: items for label, items in grouped.items() if items}

def home(request):
    return render(request, 'core/home.html')


@staff_member_required
def bulk_upload_page(request):
    """Render the staff-only bulk import page for students and faculty."""
    return render(request, 'core/bulk_upload.html')


@staff_member_required
def student_list(request):
    from django.core.paginator import Paginator
    qs = Student.objects.all().order_by('student_id')
    q = request.GET.get('q', '').strip()
    dept = request.GET.get('department', '').strip()
    year = request.GET.get('year', '').strip()
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(student_id__icontains=q) | Q(email__icontains=q))
    if dept:
        qs = qs.filter(department=dept)
    if year:
        qs = qs.filter(year=year)
    departments = Student.objects.order_by().values_list('department', flat=True).distinct()
    page = Paginator(qs, 25).get_page(request.GET.get('page'))
    return render(request, 'core/student_list.html', {
        'students': page, 'departments': departments, 'q': q,
        'department_filter': dept, 'year_filter': year,
    })


@staff_member_required
def add_student(request):
    if request.method == 'POST':
        student_id = request.POST.get('student_id', '').strip()
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        department = request.POST.get('department', '').strip()
        phone = request.POST.get('phone', '').strip()
        year = request.POST.get('year', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not all([student_id, full_name, email, department, phone, year, password]):
            messages.error(request, 'Please fill all required student details.')
        elif password != confirm_password:
            messages.error(request, 'Portal passwords do not match.')
        elif Student.objects.filter(student_id=student_id).exists():
            messages.error(request, 'Student ID already exists.')
        elif Student.objects.filter(email__iexact=email).exists():
            messages.error(request, 'Email already exists.')
        elif get_user_model().objects.filter(username__iexact=student_id).exists():
            messages.error(request, 'A login username with this Student ID already exists.')
        else:
            try:
                parsed_year = int(year)
                if parsed_year not in (1, 2, 3, 4):
                    raise ValueError('Year must be 1 to 4.')
                validate_email(email)
                validate_password(password)
                with transaction.atomic():
                    user = get_user_model().objects.create_user(
                        username=student_id, email=email, password=password,
                        first_name=full_name.split()[0] if full_name else '',
                    )
                    Student.objects.create(
                        user=user, student_id=student_id, full_name=full_name,
                        email=email, department=department, phone=phone, year=parsed_year,
                    )
                messages.success(request, f'Student and login account created. Username: {student_id}')
                return redirect('student_list')
            except (ValueError, TypeError):
                messages.error(request, 'Please enter a valid year.')
            except ValidationError as error:
                messages.error(request, 'Please check the email and password: ' + ' '.join(error.messages))
            except Exception:
                messages.error(request, 'Could not create student/login account. Check the entered details and try again.')
    return render(request, 'core/add_student.html')


@staff_member_required
def faculty_list(request):
    qs = Faculty.objects.all().order_by('faculty_id')
    q = request.GET.get('q', '').strip()
    dept = request.GET.get('department', '').strip()
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(faculty_id__icontains=q) | Q(email__icontains=q) | Q(subject__icontains=q))
    if dept:
        qs = qs.filter(department=dept)
    departments = Faculty.objects.order_by().values_list('department', flat=True).distinct()
    from django.core.paginator import Paginator
    page = Paginator(qs, 25).get_page(request.GET.get('page'))
    return render(request, 'core/faculty_list.html', {
        'faculties': page, 'departments': departments, 'q': q,
        'department_filter': dept,
    })


@staff_member_required
def add_faculty(request):
    if request.method == 'POST':
        faculty_id = request.POST.get('faculty_id', '').strip()
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        department = request.POST.get('department', '').strip()
        subject = request.POST.get('subject', '').strip()
        qualification = request.POST.get('qualification', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not all([faculty_id, full_name, email, phone, department, subject, qualification, password]):
            messages.error(request, 'Please fill all required faculty details.')
        elif password != confirm_password:
            messages.error(request, 'Portal passwords do not match.')
        elif Faculty.objects.filter(faculty_id=faculty_id).exists():
            messages.error(request, 'Faculty ID already exists.')
        elif Faculty.objects.filter(email__iexact=email).exists():
            messages.error(request, 'Email already exists.')
        elif get_user_model().objects.filter(username__iexact=faculty_id).exists():
            messages.error(request, 'A login username with this Faculty ID already exists.')
        else:
            try:
                validate_email(email)
                validate_password(password)
                with transaction.atomic():
                    user = get_user_model().objects.create_user(
                        username=faculty_id, email=email, password=password,
                        first_name=full_name.split()[0] if full_name else '',
                    )
                    Faculty.objects.create(
                        user=user, faculty_id=faculty_id, full_name=full_name,
                        email=email, phone=phone, department=department,
                        subject=subject, qualification=qualification,
                    )
                messages.success(request, f'Faculty and login account created. Username: {faculty_id}')
                return redirect('faculty_list')
            except ValidationError as error:
                messages.error(request, 'Please check the email and password: ' + ' '.join(error.messages))
            except Exception:
                messages.error(request, 'Could not create faculty/login account. Check the entered details and try again.')
    return render(request, 'core/add_faculty.html')


@staff_member_required
def add_attendance(request):
    students = Student.objects.all().order_by('student_id')

    if request.method == 'POST':
        student_id = request.POST.get('student')
        date = request.POST.get('date')
        status = request.POST.get('status')
        remarks = request.POST.get('remarks', '').strip()

        if not all([student_id, date, status]):
            messages.error(request, 'Please fill all required fields.')

        elif status not in ['Present', 'Absent', 'Late']:
            messages.error(request, 'Invalid attendance status.')

        else:
            student = Student.objects.filter(pk=student_id).first()

            if not student:
                messages.error(request, 'Please select a valid student.')

            elif Attendance.objects.filter(
                student=student,
                date=date
            ).exists():
                messages.error(
                    request,
                    'Attendance for this student on this date already exists.'
                )

            else:
                Attendance.objects.create(
                    student=student,
                    date=date,
                    status=status,
                    remarks=remarks
                )

                messages.success(
                    request,
                    'Attendance saved successfully!'
                )
                return redirect('attendance_list')

    # IMPORTANT: Ee return function lopala, if block bayata undali!
    return render(
        request,
        'core/add_attendance.html',
        {'students': students}
    )


@staff_member_required
def attendance_list(request):
    attendances = Attendance.objects.select_related('student').all()

    return render(
        request,
        'core/attendance_list.html',
        {'attendances': attendances}
    )

@staff_member_required
def examination_list(request):
    examinations = Examination.objects.all().order_by('exam_date')

    return render(
        request,
        'core/examination_list.html',
        {'examinations': examinations}
    )


@staff_member_required
def add_examination(request):
    if request.method == 'POST':
        exam_name = request.POST.get('exam_name', '').strip()
        subject = request.POST.get('subject', '').strip()
        exam_date = request.POST.get('exam_date')
        total_marks = request.POST.get('total_marks')

        if not all([exam_name, subject, exam_date, total_marks]):
            messages.error(request, 'Please fill all required fields.')

        else:
            try:
                total_marks = int(total_marks)

                if total_marks <= 0:
                    messages.error(request, 'Total marks must be greater than zero.')

                else:
                    Examination.objects.create(
                        exam_name=exam_name,
                        subject=subject,
                        exam_date=exam_date,
                        total_marks=total_marks
                    )

                    messages.success(request, 'Examination added successfully!')
                    return redirect('examination_list')

            except ValueError:
                messages.error(request, 'Please enter valid total marks.')

    return render(request, 'core/add_examination.html')

@staff_member_required
def result_list(request):
    results = ExamResult.objects.select_related(
        'student', 'examination'
    ).all().order_by('examination__exam_date', 'examination__exam_name', 'examination__subject', 'student__student_id')
    return render(request, 'core/result_list.html', {
        'results': results,
        'result_groups': group_results_by_exam_category(results),
    })


@staff_member_required
def add_result(request):
    students = Student.objects.all()
    examinations = Examination.objects.all()

    if request.method == 'POST':
        student_id = request.POST.get('student')
        examination_id = request.POST.get('examination')
        marks = request.POST.get('marks_obtained')
        remarks = request.POST.get('remarks', '')

        student = Student.objects.filter(pk=student_id).first()
        examination = Examination.objects.filter(pk=examination_id).first()

        if not student or not examination or not marks:
            messages.error(request, 'Please fill all required fields.')
        else:
            try:
                marks = int(marks)

                if marks < 0 or marks > examination.total_marks:
                    messages.error(request, 'Invalid marks entered.')
                elif ExamResult.objects.filter(
                    student=student,
                    examination=examination
                ).exists():
                    messages.error(request, 'Result already exists.')
                else:
                    ExamResult.objects.create(
                        student=student,
                        examination=examination,
                        marks_obtained=marks,
                        remarks=remarks
                    )
                    messages.success(request, 'Result added successfully!')
                    return redirect('result_list')

            except ValueError:
                messages.error(request, 'Please enter valid marks.')

    return render(request, 'core/add_result.html', {
        'students': students,
        'examinations': examinations
    })

@staff_member_required
def edit_result(request, result_id):
    result = get_object_or_404(ExamResult.objects.select_related('student', 'examination'), pk=result_id)
    students = Student.objects.all().order_by('student_id')
    examinations = Examination.objects.all().order_by('exam_date', 'exam_name', 'subject')
    if request.method == 'POST':
        student = Student.objects.filter(pk=request.POST.get('student')).first()
        examination = Examination.objects.filter(pk=request.POST.get('examination')).first()
        marks_raw = request.POST.get('marks_obtained', '').strip()
        remarks = request.POST.get('remarks', '').strip()
        if not student or not examination or not marks_raw:
            messages.error(request, 'Please complete all fields.')
        else:
            try:
                marks = int(marks_raw)
                if marks < 0 or marks > examination.total_marks:
                    messages.error(request, f'Marks must be between 0 and {examination.total_marks}.')
                elif ExamResult.objects.exclude(pk=result.pk).filter(student=student, examination=examination).exists():
                    messages.error(request, 'This student already has a result for the selected exam.')
                else:
                    result.student = student
                    result.examination = examination
                    result.marks_obtained = marks
                    result.remarks = remarks
                    result.save()
                    messages.success(request, 'Exam result updated successfully.')
                    return redirect('result_list')
            except ValueError:
                messages.error(request, 'Marks must be a whole number.')
    return render(request, 'core/add_result.html', {
        'students': students, 'examinations': examinations, 'result': result,
        'is_edit': True,
    })


@staff_member_required
def timetable_list(request):
    timetables = Timetable.objects.select_related('faculty').all().order_by(
        'day', 'start_time'
    )

    return render(request, 'core/timetable_list.html', {
        'timetables': timetables
    })


@staff_member_required
def add_timetable(request):
    faculties = Faculty.objects.all()

    if request.method == 'POST':
        department = request.POST.get('department')
        year = request.POST.get('year')
        section = request.POST.get('section')
        subject = request.POST.get('subject')
        faculty_id = request.POST.get('faculty')
        day = request.POST.get('day')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        room_number = request.POST.get('room_number')

        faculty = Faculty.objects.filter(pk=faculty_id).first()

        if not all([department, year, section, subject, faculty,
                    day, start_time, end_time, room_number]):
            messages.error(request, 'Please fill all required fields.')

        elif start_time >= end_time:
            messages.error(request, 'End time must be after start time.')

        else:
            overlaps = Timetable.objects.filter(
                day=day, start_time__lt=end_time, end_time__gt=start_time
            ).filter(
                Q(faculty=faculty) | Q(room_number=room_number) |
                Q(department=department, year=year, section=section)
            )
            if overlaps.exists():
                messages.error(request, 'Schedule conflict: faculty, room, or class already has a timetable entry at this time.')
                return render(request, 'core/add_timetable.html', {'faculties': faculties})
            Timetable.objects.create(
                department=department,
                year=year,
                section=section,
                subject=subject,
                faculty=faculty,
                day=day,
                start_time=start_time,
                end_time=end_time,
                room_number=room_number
            )

            messages.success(request, 'Timetable added successfully!')
            return redirect('timetable_list')

    return render(request, 'core/add_timetable.html', {
        'faculties': faculties
    })

@staff_member_required
def fees_list(request):
    fees = Fee.objects.select_related('student').all().order_by('-due_date')

    return render(request, 'core/fees_list.html', {
        'fees': fees
    })


@staff_member_required
def add_fee(request):
    students = Student.objects.all()

    if request.method == 'POST':
        student_id = request.POST.get('student')
        total_amount = request.POST.get('total_amount')
        paid_amount = request.POST.get('paid_amount')
        due_date = request.POST.get('due_date')
        payment_date = request.POST.get('payment_date')

        student = Student.objects.filter(pk=student_id).first()

        try:
            total = Decimal(total_amount)
            paid = Decimal(paid_amount or '0')

            if not student or not due_date:
                messages.error(request, 'Please fill all required fields.')

            elif total <= 0 or paid < 0 or paid > total:
                messages.error(request, 'Please enter valid fee amounts.')

            else:
                if paid == total:
                    status = 'Paid'
                elif paid > 0:
                    status = 'Partial'
                else:
                    status = 'Pending'

                Fee.objects.create(
                    student=student,
                    total_amount=total,
                    paid_amount=paid,
                    due_date=due_date,
                    payment_date=payment_date or None,
                    payment_status=status
                )

                messages.success(request, 'Fee details added successfully!')
                return redirect('fees_list')

        except (ValueError, TypeError, ArithmeticError):
            messages.error(request, 'Please enter valid amount values.')

    return render(request, 'core/add_fee.html', {
        'students': students
    })

@staff_member_required
def book_list(request):
    books = Book.objects.all().order_by('title')
    return render(request, 'core/book_list.html', {'books': books})


@staff_member_required
def add_book(request):
    if request.method == 'POST':
        book_id = request.POST.get('book_id', '').strip()
        title = request.POST.get('title', '').strip()
        author = request.POST.get('author', '').strip()
        category = request.POST.get('category', '').strip()
        publisher = request.POST.get('publisher', '').strip()
        total_copies = request.POST.get('total_copies', '1')

        try:
            total = int(total_copies)

            if not all([book_id, title, author, category]):
                messages.error(request, 'Please fill all required fields.')
            elif total < 1:
                messages.error(request, 'Total copies must be at least 1.')
            elif Book.objects.filter(book_id=book_id).exists():
                messages.error(request, 'Book ID already exists.')
            else:
                Book.objects.create(
                    book_id=book_id,
                    title=title,
                    author=author,
                    category=category,
                    publisher=publisher,
                    total_copies=total,
                    available_copies=total
                )
                messages.success(request, 'Book added successfully!')
                return redirect('book_list')

        except ValueError:
            messages.error(request, 'Please enter a valid number of copies.')

    return render(request, 'core/add_book.html')

@staff_member_required
def issue_book(request):
    books = Book.objects.filter(available_copies__gt=0)
    students = Student.objects.all()

    if request.method == 'POST':
        book_id = request.POST.get('book')
        student_id = request.POST.get('student')
        due_date = request.POST.get('due_date')

        book = Book.objects.filter(pk=book_id).first()
        student = Student.objects.filter(pk=student_id).first()

        if not book or not student or not due_date:
            messages.error(request, 'Please fill all required fields.')

        elif book.available_copies <= 0:
            messages.error(request, 'This book is not available.')

        else:
            with transaction.atomic():
                book = Book.objects.select_for_update().get(pk=book.pk)

                if book.available_copies <= 0:
                    messages.error(request, 'This book is not available.')
                else:
                    BookIssue.objects.create(
                        book=book,
                        student=student,
                        issue_date=timezone.localdate(),
                        due_date=due_date
                    )

                    book.available_copies -= 1
                    book.save(update_fields=['available_copies'])

                    messages.success(request, 'Book issued successfully!')
                    return redirect('issued_books')

    return render(request, 'core/issue_book.html', {
        'books': books,
        'students': students
    })

@staff_member_required
def issued_books(request):
    issues = BookIssue.objects.select_related(
        'book', 'student'
    ).all().order_by('-issue_date')

    return render(request, 'core/issued_books.html', {
        'issues': issues
    })

@staff_member_required
def return_book(request, issue_id):
    if request.method == 'POST':
        with transaction.atomic():
            issue = BookIssue.objects.select_for_update().select_related('book').filter(id=issue_id).first()
            if not issue:
                messages.error(request, 'Book issue record not found.')
                return redirect('issued_books')
            if not issue.is_returned:
                today = timezone.localdate()
                issue.return_date = today
                issue.is_returned = True
                if today > issue.due_date:
                    issue.fine_amount = Decimal((today - issue.due_date).days * 5)
                issue.save(update_fields=['return_date', 'is_returned', 'fine_amount'])
                book = Book.objects.select_for_update().get(pk=issue.book_id)
                book.available_copies = min(book.total_copies, book.available_copies + 1)
                book.save(update_fields=['available_copies'])
                messages.success(request, 'Book returned successfully!')
            else:
                messages.warning(request, 'This book is already returned.')

    return redirect('issued_books')

@staff_member_required
def add_notification(request):

    if request.method == 'POST':
        title = request.POST.get('title')
        message = request.POST.get('message')
        audience = request.POST.get('audience')

        if title and message and audience:
            Notification.objects.create(
                title=title,
                message=message,
                audience=audience
            )

            messages.success(request, 'Notification added successfully!')
            return redirect('notification_list')

    return render(request, 'core/add_notification.html')


@staff_member_required
def notification_list(request):

    notifications = Notification.objects.all().order_by('-created_at')

    return render(request, 'core/notification_list.html', {
        'notifications': notifications
    })

@staff_member_required
def delete_notification(request, notification_id):

    if request.method == 'POST':
        notification = Notification.objects.filter(
            id=notification_id
        ).first()

        if notification:
            notification.delete()
            messages.success(request, 'Notification deleted successfully!')

    return redirect('notification_list')

@staff_member_required
def add_parent(request):
    students = Student.objects.all()
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        student_id = request.POST.get('student')
        relationship = request.POST.get('relationship')
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        student = Student.objects.filter(pk=student_id).first()
        relationship_values = {'Father', 'Mother', 'Guardian'}

        if not all([full_name, email, phone, student, password]) or relationship not in relationship_values:
            messages.error(request, 'Please provide valid parent details and select a student.')
        elif password != confirm_password:
            messages.error(request, 'Portal passwords do not match.')
        elif Parent.objects.filter(email__iexact=email).exists():
            messages.error(request, 'A parent with this email already exists.')
        elif get_user_model().objects.filter(username__iexact=email).exists():
            messages.error(request, 'A login account with this email already exists.')
        else:
            try:
                validate_email(email)
                validate_password(password)
                with transaction.atomic():
                    user = get_user_model().objects.create_user(
                        username=email, email=email, password=password,
                        first_name=full_name.split()[0] if full_name else '',
                    )
                    Parent.objects.create(
                        user=user, full_name=full_name, email=email, phone=phone,
                        student=student, relationship=relationship,
                    )
                messages.success(request, f'Parent and portal account created. Login email: {email}')
                return redirect('parent_list')
            except ValidationError as error:
                messages.error(request, 'Please check the email and password: ' + ' '.join(error.messages))
            except Exception:
                messages.error(request, 'Could not create parent login. Check the entered details and try again.')
    return render(request, 'core/add_parent.html', {'students': students})


@staff_member_required
def parent_account_setup(request, parent_id):
    parent = get_object_or_404(Parent, pk=parent_id)
    if request.method == 'POST':
        email = request.POST.get('email', parent.email or '').strip().lower()
        password = request.POST.get('password', '')
        confirm = request.POST.get('confirm_password', '')
        if not email:
            messages.error(request, 'Enter a parent email address for login.')
        elif Parent.objects.exclude(pk=parent.pk).filter(email__iexact=email).exists():
            messages.error(request, 'Another parent record already uses this email.')
        elif password != confirm:
            messages.error(request, 'Passwords do not match.')
        else:
            try:
                validate_email(email)
                validate_password(password)
                UserModel = get_user_model()
                with transaction.atomic():
                    user = parent.user
                    if user is None:
                        user = UserModel.objects.filter(username__iexact=email).first()
                        if user and (user.email or '').lower() != email:
                            raise ValueError('This username belongs to another account.')
                        if user and hasattr(user, 'parent_profile') and user.parent_profile.pk != parent.pk:
                            raise ValueError('This account is already linked to another parent.')
                        if user and (hasattr(user, 'student_profile') or hasattr(user, 'faculty_profile')):
                            raise ValueError('This login is already assigned to a student or faculty account.')
                        if user is None:
                            user = UserModel.objects.create_user(username=email, email=email, password=password)
                        else:
                            user.username = email
                            user.email = email
                            user.set_password(password)
                            user.save()
                        parent.user = user
                    else:
                        if hasattr(user, 'student_profile') or hasattr(user, 'faculty_profile'):
                            raise ValueError('This login is already assigned to a student or faculty account.')
                        username_conflict = UserModel.objects.filter(username__iexact=email).exclude(pk=user.pk).exists()
                        if username_conflict:
                            raise ValueError('This email login is already used by another account.')
                        user.username = email
                        user.email = email
                        user.set_password(password)
                        user.save()
                    parent.email = email
                    parent.save(update_fields=['user', 'email'])
                messages.success(request, f'Parent portal credentials saved for {email}.')
                return redirect('parent_list')
            except ValidationError as error:
                messages.error(request, 'Please check the email and password: ' + ' '.join(error.messages))
            except Exception:
                messages.error(request, 'Could not set up account. Ensure this email is not used by another account.')
    return render(request, 'core/parent_account_setup.html', {'parent': parent})


@staff_member_required
def parent_list(request):
    parents = Parent.objects.select_related('student').all()

    return render(request, 'core/parent_list.html', {
        'parents': parents
    })

@staff_member_required
def student_account_setup(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    return _profile_account_setup(request, student, 'Student', student.student_id, student.email)


@staff_member_required
def faculty_account_setup(request, faculty_id):
    faculty = get_object_or_404(Faculty, pk=faculty_id)
    return _profile_account_setup(request, faculty, 'Faculty', faculty.faculty_id, faculty.email)


def _profile_account_setup(request, profile, role, login_username, email):
    if request.method == 'POST':
        password = request.POST.get('password', '')
        confirm = request.POST.get('confirm_password', '')
        if password != confirm:
            messages.error(request, 'Passwords do not match.')
        else:
            try:
                validate_password(password)
                UserModel = get_user_model()
                with transaction.atomic():
                    user = profile.user
                    if user is None:
                        user = UserModel.objects.filter(username=login_username).first()
                        if user and (user.email or '').lower() != (email or '').lower():
                            raise ValueError('This username belongs to another account.')
                        if user and role == 'Student' and (hasattr(user, 'faculty_profile') or hasattr(user, 'parent_profile')):
                            raise ValueError('This login is already assigned to another portal role.')
                        if user and role == 'Faculty' and (hasattr(user, 'student_profile') or hasattr(user, 'parent_profile')):
                            raise ValueError('This login is already assigned to another portal role.')
                        if user is None:
                            user = UserModel.objects.create_user(
                                username=login_username, email=email, password=password,
                                first_name=profile.full_name.split()[0] if profile.full_name else '',
                            )
                        else:
                            user.set_password(password)
                            user.save()
                        profile.user = user
                        profile.save(update_fields=['user'])
                    else:
                        if role == 'Student' and (hasattr(user, 'faculty_profile') or hasattr(user, 'parent_profile')):
                            raise ValueError('This login is already assigned to another portal role.')
                        if role == 'Faculty' and (hasattr(user, 'student_profile') or hasattr(user, 'parent_profile')):
                            raise ValueError('This login is already assigned to another portal role.')
                        username_conflict = UserModel.objects.filter(username=login_username).exclude(pk=user.pk).exists()
                        if username_conflict:
                            raise ValueError('This login ID is already used by another account.')
                        user.username = login_username
                        user.email = email
                        user.set_password(password)
                        user.save()
                messages.success(request, f'{role} portal account set up. Username: {login_username}')
                return redirect('student_list' if role == 'Student' else 'faculty_list')
            except ValidationError as error:
                messages.error(request, 'Please check the email and password: ' + ' '.join(error.messages))
            except Exception:
                messages.error(request, 'Could not set up account. The login ID may already belong to another user.')
    return render(request, 'core/portal_account_setup.html', {
        'profile': profile, 'role': role, 'login_username': login_username, 'email': email,
    })


def student_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if hasattr(user, 'student_profile'):
                login(request, user)
                return redirect('student_dashboard')
            else:
                messages.error(request, 'Student account not found.')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'core/student_login.html')

@login_required(login_url='student_login')
def student_dashboard(request):
    if not hasattr(request.user, 'student_profile'):
        return redirect('student_login')

    student = request.user.student_profile

    # Attendance
    attendance_records = Attendance.objects.filter(student=student)
    total_classes = attendance_records.count()
    present_classes = attendance_records.filter(status='Present').count()

    if total_classes > 0:
        attendance_percentage = (present_classes / total_classes) * 100
    else:
        attendance_percentage = 0

    # Exam Results
    exam_results = ExamResult.objects.filter(
        student=student
    ).select_related('examination').order_by(
        'examination__exam_date', 'examination__exam_name', 'examination__subject'
    )

    # Calculate total marks
    total_marks_obtained = sum(
        result.marks_obtained for result in exam_results
    )

    total_max_marks = sum(
        result.examination.total_marks for result in exam_results
    )

    if total_max_marks > 0:
        result_percentage = (
            total_marks_obtained / total_max_marks
        ) * 100
    else:
        result_percentage = 0

    # Fees Details
    fees = Fee.objects.filter(student=student)

    total_fee = sum(fee.total_amount for fee in fees)
    total_paid = sum(fee.paid_amount for fee in fees)
    total_balance = sum(fee.balance_amount() for fee in fees)

    # Timetable
    timetable = Timetable.objects.filter(
        department=student.department,
        year=str(student.year)
        ).select_related('faculty').order_by('day', 'start_time')

    # Library - Issued Books
    issued_books = BookIssue.objects.filter(
        student=student
        ).select_related('book').order_by('-issue_date')

    # Student Notifications 
    notifications = Notification.objects.filter(
        audience__in=['All', 'Students']
        ).order_by('-created_at')

    return render(request, 'core/student_dashboard.html', {
        'student': student,
        'total_classes': total_classes,
        'present_classes': present_classes,
        'attendance_percentage': round(attendance_percentage, 2),
        'exam_results': exam_results,
        'exam_result_groups': group_results_by_exam_category(exam_results),
        'total_marks_obtained': total_marks_obtained,
        'total_max_marks': total_max_marks,
        'result_percentage': round(result_percentage, 2),
        'fees': fees,
        'total_fee': total_fee,
        'total_paid': total_paid,
        'total_balance': total_balance,
        'timetable': timetable,
        'issued_books': issued_books,
        'notifications': notifications,
        'leave_requests': LeaveRequest.objects.filter(student=student).order_by('-created_at')[:5],
    })

def student_logout(request):
    logout(request)
    return redirect('student_login')

def parent_login(request):
    if request.method == 'POST':
        email = request.POST.get('email', request.POST.get('username', '')).strip().lower()
        password = request.POST.get('password', '')
        user = authenticate(request, username=email, password=password)
        if user is None:
            parent_profile = Parent.objects.select_related('user').filter(email__iexact=email, user__isnull=False).first()
            if parent_profile and parent_profile.user:
                user = authenticate(request, username=parent_profile.user.username, password=password)
        if user is not None and hasattr(user, 'parent_profile'):
            linked_parent = user.parent_profile
            if linked_parent.email and linked_parent.email.lower() == email:
                login(request, user)
                return redirect('parent_dashboard')
            messages.error(request, 'This account is not registered for the entered parent email.')
        else:
            messages.error(request, 'Invalid parent email or password, or parent account not set up.')
    return render(request, 'core/parent_login.html')


@login_required(login_url='parent_login')
def parent_dashboard(request):
    if not hasattr(request.user, 'parent_profile'):
        return redirect('parent_login')

    parent = request.user.parent_profile
    student = parent.student
    if student is None:
        messages.error(request, 'Your parent account is not linked to a student yet. Please contact the campus administrator.')
        return redirect('parent_login')

    # Attendance
    attendance_records = Attendance.objects.filter(student=student)
    total_classes = attendance_records.count()
    present_classes = attendance_records.filter(status='Present').count()

    attendance_percentage = (
        (present_classes / total_classes) * 100
        if total_classes > 0 else 0
    )

    # Exam Results
    exam_results = ExamResult.objects.filter(
        student=student
    ).select_related('examination').order_by(
        'examination__exam_date', 'examination__exam_name', 'examination__subject'
    )

    # Fees
    fees = Fee.objects.filter(student=student)
    total_fee = sum(f.total_amount for f in fees)
    total_paid = sum(f.paid_amount for f in fees)
    total_balance = sum(f.balance_amount() for f in fees)

    return render(request, 'core/parent_dashboard.html', {
        'parent': parent,
        'student': student,
        'total_classes': total_classes,
        'present_classes': present_classes,
        'attendance_percentage': round(attendance_percentage, 2),
        'exam_results': exam_results,
        'exam_result_groups': group_results_by_exam_category(exam_results),
        'fees': fees,
        'total_fee': total_fee,
        'total_paid': total_paid,
        'total_balance': total_balance,
    })

def parent_logout(request):
    logout(request)
    return redirect('parent_login')

def faculty_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if hasattr(user, 'faculty_profile'):
                login(request, user)
                return redirect('faculty_dashboard')
            else:
                messages.error(request, 'Faculty account not found.')
        else:
            messages.error(request, 'Invalid Faculty ID or password.')

    return render(request, 'core/faculty_login.html')

def faculty_profile(request):
    if not hasattr(request.user, 'faculty_profile'):
        return redirect('faculty_login')

    faculty = request.user.faculty_profile

    return render(request, 'core/faculty_profile.html', {
        'faculty': faculty,
    })

@login_required(login_url='faculty_login')
def faculty_students(request):
    if not hasattr(request.user, 'faculty_profile'):
        return redirect('faculty_login')

    faculty = request.user.faculty_profile

    students = Student.objects.filter(
        department=faculty.department
    ).order_by('student_id')

    return render(request, 'core/faculty_students.html', {
        'faculty': faculty,
        'students': students,
    })

@login_required(login_url='faculty_login')
def faculty_timetable(request):
    if not hasattr(request.user, 'faculty_profile'):
        return redirect('faculty_login')

    faculty = request.user.faculty_profile

    timetable = Timetable.objects.filter(
        faculty=faculty
    ).order_by('day', 'start_time')

    return render(request, 'core/faculty_timetable.html', {
        'faculty': faculty,
        'timetable': timetable,
    })

def faculty_logout(request):
    logout(request)
    return redirect('faculty_login')

@login_required(login_url='faculty_login')
def faculty_attendance(request):
    if not hasattr(request.user, 'faculty_profile'):
        return redirect('faculty_login')

    faculty = request.user.faculty_profile

    students = Student.objects.filter(
        department=faculty.department
    ).order_by('student_id')

    if request.method == 'POST':
        attendance_date = request.POST.get('date')

        for student in students:
            status = request.POST.get(f'status_{student.id}')
            remarks = request.POST.get(f'remarks_{student.id}', '')

            if status in ['Present', 'Absent', 'Late']:
                Attendance.objects.update_or_create(
                    student=student,
                    date=attendance_date,
                    defaults={
                        'status': status,
                        'remarks': remarks
                    }
                )

        messages.success(request, 'Attendance saved successfully!')
        return redirect('faculty_attendance')

    return render(request, 'core/faculty_attendance.html', {
        'faculty': faculty,
        'students': students,
    })

@login_required(login_url='faculty_login')
def faculty_attendance_records(request):
    if not hasattr(request.user, 'faculty_profile'):
        return redirect('faculty_login')

    faculty = request.user.faculty_profile

    records = Attendance.objects.filter(
        student__department=faculty.department
    ).select_related('student').order_by('-date')

    return render(request, 'core/faculty_attendance_records.html', {
        'faculty': faculty,
        'records': records,
    })

@login_required(login_url='faculty_login')
def faculty_marks_entry(request):
    if not hasattr(request.user, 'faculty_profile'):
        return redirect('faculty_login')

    faculty = request.user.faculty_profile
    examinations = Examination.objects.filter(subject=faculty.subject).order_by('exam_date', 'exam_name')
    students = Student.objects.filter(department=faculty.department).order_by('student_id')

    if request.method == 'POST':
        examination = examinations.filter(pk=request.POST.get('examination')).first()
        if not examination:
            messages.error(request, 'Select an examination for your assigned subject.')
            return redirect('faculty_marks_entry')

        for student in students:
            marks = request.POST.get(f'marks_{student.id}')
            remarks = request.POST.get(f'remarks_{student.id}', '')

            if marks not in ('', None):
                try:
                    marks = int(marks)
                except (ValueError, TypeError):
                    messages.error(request, f'Marks must be a whole number for {student.full_name}.')
                    return redirect(f'{request.path}?examination={examination.pk}')

                if marks < 0 or marks > examination.total_marks:
                    messages.error(request, f'Invalid marks for {student.full_name}. Enter 0 to {examination.total_marks}.')
                    return redirect(f'{request.path}?examination={examination.pk}')

                ExamResult.objects.update_or_create(
                    examination=examination,
                    student=student,
                    defaults={'marks_obtained': marks, 'remarks': remarks}
                )

        messages.success(request, 'Exam marks saved. Existing entries can be edited by changing values and saving again.')
        return redirect(f'{request.path}?examination={examination.pk}')

    selected_exam = examinations.filter(pk=request.GET.get('examination')).first()
    existing_results = {}
    if selected_exam:
        existing_results = {
            result.student_id: result
            for result in ExamResult.objects.filter(examination=selected_exam, student__in=students)
        }

    return render(request, 'core/faculty_marks_entry.html', {
        'faculty': faculty, 'examinations': examinations, 'students': students,
        'selected_exam': selected_exam, 'existing_results': existing_results,
    })


@login_required(login_url='faculty_login')
def faculty_results(request):
    if not hasattr(request.user, 'faculty_profile'):
        return redirect('faculty_login')

    faculty = request.user.faculty_profile

    results = ExamResult.objects.filter(
        student__department=faculty.department,
        examination__subject=faculty.subject,
    ).select_related(
        'student', 'examination'
    ).order_by('examination__exam_date', 'examination__exam_name', 'examination__subject', 'student__full_name')

    return render(request, 'core/faculty_results.html', {
        'faculty': faculty,
        'results': results,
        'result_groups': group_results_by_exam_category(results),
    })

@login_required(login_url='faculty_login')
def faculty_dashboard(request):

    if not hasattr(request.user, 'faculty_profile'):
        return redirect('faculty_login')

    faculty = request.user.faculty_profile

    students = Student.objects.filter(
        department=faculty.department
    )

    timetable = Timetable.objects.filter(
        faculty=faculty
    ).order_by('day', 'start_time')

    examinations = Examination.objects.filter(
        subject=faculty.subject
    )

    attendance_count = Attendance.objects.filter(
        student__department=faculty.department
    ).count()

    results_count = ExamResult.objects.filter(
        examination__subject=faculty.subject
    ).count()

    # Faculty Attendance
    faculty_attendance = FacultyAttendance.objects.filter(
        faculty=faculty
    )

    total_days = faculty_attendance.count()

    present_count = faculty_attendance.filter(
        status='Present'
    ).count()

    absent_count = faculty_attendance.filter(
        status='Absent'
    ).count()

    late_count = faculty_attendance.filter(
        status='Late'
    ).count()

    if total_days > 0:
        attendance_percentage = round(
            (present_count / total_days) * 100, 2
        )
    else:
        attendance_percentage = 0

    context = {
        'faculty': faculty,
        'students_count': students.count(),
        'timetable': timetable,
        'examinations': examinations,
        'attendance_count': attendance_count,
        'results_count': results_count,

        # Faculty attendance details
        'total_days': total_days,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'attendance_percentage': attendance_percentage,
        'leave_requests': LeaveRequest.objects.filter(faculty=faculty).order_by('-created_at')[:5],
    }

    return render(
        request,
        'core/faculty_dashboard.html',
        context
    )

@login_required(login_url='faculty_login')
def faculty_my_attendance(request):

    if not hasattr(request.user, 'faculty_profile'):
        return redirect('faculty_login')

    faculty = request.user.faculty_profile

    attendance_records = FacultyAttendance.objects.filter(
        faculty=faculty
    ).order_by('-date')

    total_days = attendance_records.count()

    present_count = attendance_records.filter(status='Present').count()
    absent_count = attendance_records.filter(status='Absent').count()
    late_count = attendance_records.filter(status='Late').count()

    attendance_percentage = 0

    if total_days > 0:
        attendance_percentage = round(
            (present_count / total_days) * 100, 2
        )

    context = {
        'faculty': faculty,
        'attendance_records': attendance_records,
        'total_days': total_days,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'attendance_percentage': attendance_percentage,
    }

    return render(
        request,
        'core/faculty_my_attendance.html',
        context
    )


@staff_member_required
def admin_faculty_attendance(request):

    faculties = Faculty.objects.all().order_by('faculty_id')

    attendance_date = request.GET.get('date') or request.POST.get('date')

    existing_attendance = {}

    if attendance_date:
        records = FacultyAttendance.objects.filter(date=attendance_date)

        for record in records:
            existing_attendance[record.faculty_id] = record

    if request.method == 'POST':

        if not attendance_date:
            messages.error(request, 'Please select attendance date.')
            return redirect('admin_faculty_attendance')

        for faculty in faculties:
            
            status = request.POST.get(f'status_{faculty.id}')
            remarks = request.POST.get(f'remarks_{faculty.id}', '')
            
            if status in ['Present', 'Absent', 'Late']:
                
                
                record, created = FacultyAttendance.objects.get_or_create(
                    faculty=faculty,
                    date=attendance_date,
                    defaults={
                        'status': status,
                        'remarks': remarks
                    }
                )
                
                if not created:
                    record.status = status
                    record.remarks = remarks
                    record.save()

        messages.success(
            request,
            'Faculty attendance saved successfully!'
        )

        return redirect(
            f'/admin/faculty-attendance/?date={attendance_date}'
        )

    context = {
        'faculties': faculties,
        'attendance_date': attendance_date,
        'existing_attendance': existing_attendance,
    }

    return render(
        request,
        'core/admin_faculty_attendance.html',
        context
    )

@staff_member_required
def admin_analytics(request):
    """Admin-only dashboard and reporting overview; uses existing tables only."""
    from django.db.models import Count, Sum, Avg, F
    from django.db.models.functions import TruncMonth
    from django.utils import timezone
    students_by_department = list(
        Student.objects.values('department').annotate(total=Count('id')).order_by('department')
    )
    faculty_by_department = list(
        Faculty.objects.values('department').annotate(total=Count('id')).order_by('department')
    )
    attendance_counts = Attendance.objects.values('status').annotate(total=Count('id'))
    attendance_map = {item['status']: item['total'] for item in attendance_counts}
    attendance_total = sum(attendance_map.values())
    attendance_present = attendance_map.get('Present', 0)
    attendance_percent = round(attendance_present * 100 / attendance_total, 2) if attendance_total else 0
    exam_stats = ExamResult.objects.aggregate(
        result_count=Count('id'), average_marks=Avg('marks_obtained')
    )
    fee_stats = Fee.objects.aggregate(total_due=Sum('total_amount'), total_paid=Sum('paid_amount'))
    total_due = fee_stats['total_due'] or Decimal('0')
    total_paid = fee_stats['total_paid'] or Decimal('0')
    library_stats = {
        'book_titles': Book.objects.count(),
        'copies_total': Book.objects.aggregate(total=Sum('total_copies'))['total'] or 0,
        'copies_available': Book.objects.aggregate(total=Sum('available_copies'))['total'] or 0,
        'active_issues': BookIssue.objects.filter(is_returned=False).count(),
        'overdue': BookIssue.objects.filter(is_returned=False, due_date__lt=timezone.localdate()).count(),
    }
    monthly_attendance = list(
        Attendance.objects.annotate(month=TruncMonth('date')).values('month').annotate(total=Count('id')).order_by('month')
    )
    context = {
        'student_count': Student.objects.count(),
        'faculty_count': Faculty.objects.count(),
        'parent_count': Parent.objects.count(),
        'students_by_department': students_by_department,
        'faculty_by_department': faculty_by_department,
        'attendance_map': attendance_map,
        'attendance_total': attendance_total,
        'attendance_percent': attendance_percent,
        'low_attendance_threshold': 75,
        'low_attendance_students': Student.objects.annotate(
            total=Count('attendance_records'),
            present=Count('attendance_records', filter=Q(attendance_records__status='Present'))
        ).filter(total__gt=0).annotate(
            percent=F('present') * 100.0 / F('total')
        ).filter(percent__lt=75).count(),
        'exam_stats': exam_stats,
        'fee_total': total_due,
        'fee_paid': total_paid,
        'fee_pending': max(total_due-total_paid, Decimal('0')),
        'library_stats': library_stats,
        'monthly_attendance': monthly_attendance,
        'export_types': [('students','Students'),('faculty','Faculty'),('attendance','Attendance'),('results','Exam results'),('fees','Fees'),('library','Library')],
    }
    return render(request, 'core/admin_analytics.html', context)


@staff_member_required
def report_export(request):
    """Export basic reports to CSV without installing additional libraries."""
    import csv
    from django.http import HttpResponse
    report_type = request.GET.get('type', 'students')
    allowed = {'students', 'faculty', 'attendance', 'results', 'fees', 'library'}
    if report_type not in allowed:
        messages.error(request, 'Unknown report type.')
        return redirect('admin_analytics')
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    if report_type == 'students':
        writer.writerow(['Student ID','Full name','Email','Department','Phone','Year'])
        for row in Student.objects.order_by('student_id').values_list('student_id','full_name','email','department','phone','year'):
            writer.writerow(row)
    elif report_type == 'faculty':
        writer.writerow(['Faculty ID','Full name','Email','Phone','Department','Subject','Qualification'])
        for row in Faculty.objects.order_by('faculty_id').values_list('faculty_id','full_name','email','phone','department','subject','qualification'):
            writer.writerow(row)
    elif report_type == 'attendance':
        writer.writerow(['Student ID','Student name','Department','Date','Status','Remarks'])
        for a in Attendance.objects.select_related('student').order_by('-date'):
            writer.writerow([a.student.student_id,a.student.full_name,a.student.department,a.date,a.status,a.remarks])
    elif report_type == 'results':
        writer.writerow(['Student ID','Student name','Exam','Subject','Exam date','Marks','Total marks','Percentage','Remarks'])
        for r in ExamResult.objects.select_related('student','examination').order_by('student__student_id'):
            writer.writerow([r.student.student_id,r.student.full_name,r.examination.exam_name,r.examination.subject,r.examination.exam_date,r.marks_obtained,r.examination.total_marks,r.percentage(),r.remarks])
    elif report_type == 'fees':
        writer.writerow(['Student ID','Student name','Total amount','Paid amount','Balance','Due date','Status'])
        for f in Fee.objects.select_related('student').order_by('due_date'):
            writer.writerow([f.student.student_id if f.student else '',f.student.full_name if f.student else '',f.total_amount,f.paid_amount,f.balance_amount(),f.due_date,f.payment_status])
    else:
        writer.writerow(['Book ID','Title','Author','Category','Total copies','Available copies','Active issues','Overdue issues'])
        for b in Book.objects.order_by('book_id'):
            active=b.issues.filter(is_returned=False)
            writer.writerow([b.book_id,b.title,b.author,b.category,b.total_copies,b.available_copies,active.count(),active.filter(due_date__lt=timezone.localdate()).count()])
    return response


@login_required(login_url='home')
def leave_request_portal(request):
    """Student/faculty submit leave requests and view their own history."""
    student = getattr(request.user, 'student_profile', None)
    faculty = getattr(request.user, 'faculty_profile', None)
    if student and faculty:
        messages.error(request, 'This login is linked to both student and faculty profiles. Ask the administrator to correct it.')
        return redirect('home')
    if not student and not faculty:
        messages.error(request, 'Leave requests are available only to student and faculty accounts.')
        return redirect('home')
    applicant_filter = {'student': student} if student else {'faculty': faculty}
    if request.method == 'POST':
        # Attach the authenticated applicant before ModelForm validation so
        # LeaveRequest.clean() can enforce exactly one student/faculty owner.
        form = LeaveRequestForm(request.POST, instance=LeaveRequest(student=student, faculty=faculty))
        if form.is_valid():
            leave = form.save(commit=False)
            leave.student = student
            leave.faculty = faculty
            leave.full_clean()
            leave.save()
            messages.success(request, 'Leave request submitted. You can track its status below.')
            return redirect('leave_request_portal')
    else:
        form = LeaveRequestForm(instance=LeaveRequest(student=student, faculty=faculty))
    requests_qs = LeaveRequest.objects.filter(**applicant_filter).order_by('-created_at')
    return render(request, 'core/leave_request_portal.html', {
        'form': form, 'leave_requests': requests_qs,
        'portal_role': 'Student' if student else 'Faculty',
    })


@staff_member_required
def leave_review_list(request):
    requests_qs = LeaveRequest.objects.select_related('student', 'faculty', 'reviewed_by').order_by('-created_at')
    status_filter = request.GET.get('status', 'Pending')
    if status_filter in dict(LeaveRequest.STATUS_CHOICES):
        requests_qs = requests_qs.filter(status=status_filter)
    return render(request, 'core/leave_review_list.html', {
        'leave_requests': requests_qs, 'status_filter': status_filter,
        'status_choices': LeaveRequest.STATUS_CHOICES,
    })


@staff_member_required
def leave_review_action(request, leave_id):
    if request.method != 'POST':
        return redirect('leave_review_list')
    leave = get_object_or_404(LeaveRequest, pk=leave_id, status='Pending')
    decision = request.POST.get('decision')
    if decision not in ('Approved', 'Rejected'):
        messages.error(request, 'Invalid review action.')
        return redirect('leave_review_list')
    leave.status = decision
    leave.reviewed_by = request.user
    leave.reviewed_at = timezone.now()
    leave.review_comment = request.POST.get('review_comment', '').strip()[:500]
    leave.full_clean()
    leave.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'review_comment'])
    messages.success(request, f'Leave request {decision.lower()}.')
    return redirect('leave_review_list')


@login_required(login_url='home')
def account_password_change(request):
    from django.contrib.auth.forms import PasswordChangeForm
    from django.contrib.auth import update_session_auth_hash
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully.')
            if hasattr(user, 'student_profile'):
                return redirect('student_dashboard')
            if hasattr(user, 'faculty_profile'):
                return redirect('faculty_dashboard')
            if hasattr(user, 'parent_profile'):
                return redirect('parent_dashboard')
            return redirect('home')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'core/password_change.html', {'form': form})