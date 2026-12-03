from django.db import models
from django.conf import settings

class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name
    
class Student(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='student_profile'
    )

    student_id = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    department = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    year = models.PositiveSmallIntegerField()

    def __str__(self):
        return f"{self.student_id} - {self.full_name}"


class Faculty(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='faculty_profile'
    )


    faculty_id = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    department = models.CharField(max_length=100)
    subject = models.CharField(max_length=100)
    qualification = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.faculty_id} - {self.full_name}"

class Attendance(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )
    date = models.DateField()
    status = models.CharField(
        max_length=10,
        choices=[
            ('Present', 'Present'),
            ('Absent', 'Absent'),
            ('Late', 'Late'),
        ]
    )
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ('student', 'date')
        ordering = ['-date', 'student__student_id']

    def __str__(self):
        return f"{self.student.full_name} - {self.date} - {self.status}"

class Examination(models.Model):
    exam_name = models.CharField(max_length=100)
    subject = models.CharField(max_length=100)
    exam_date = models.DateField()
    total_marks = models.PositiveIntegerField(default=100)

    def __str__(self):
        return f"{self.exam_name} - {self.subject}"


class ExamResult(models.Model):
    examination = models.ForeignKey(
        Examination,
        on_delete=models.CASCADE,
        related_name='results'
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='exam_results'
    )
    marks_obtained = models.PositiveIntegerField()
    remarks = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ('examination', 'student')

    def percentage(self):
        total = self.examination.total_marks
        if not total:
            return 0
        return round((self.marks_obtained / total) * 100, 2)

    def grade(self):
        percentage = self.percentage()

        if percentage >= 90:
            return 'A+'
        elif percentage >= 80:
            return 'A'
        elif percentage >= 70:
            return 'B'
        elif percentage >= 60:
            return 'C'
        elif percentage >= 50:
            return 'D'
        else:
            return 'F'

    def __str__(self):
        return f"{self.student.full_name} - {self.examination.exam_name}"

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('Admin', 'Admin'),
        ('Faculty', 'Faculty'),
        ('Student', 'Student'),
        ('Parent', 'Parent'),
    ]

    user = models.OneToOneField(
        'auth.User',
        on_delete=models.CASCADE,
        related_name='profile'
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='Student'
    )

    phone = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.role}"

class Timetable(models.Model):

    DAY_CHOICES = [
        ('Monday', 'Monday'),
        ('Tuesday', 'Tuesday'),
        ('Wednesday', 'Wednesday'),
        ('Thursday', 'Thursday'),
        ('Friday', 'Friday'),
        ('Saturday', 'Saturday'),
    ]

    department = models.CharField(max_length=100)
    year = models.CharField(max_length=20)
    section = models.CharField(max_length=10)
    subject = models.CharField(max_length=100)

    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.CASCADE
    )

    day = models.CharField(
        max_length=15,
        choices=DAY_CHOICES
    )

    start_time = models.TimeField()
    end_time = models.TimeField()

    room_number = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.department} - {self.subject} - {self.day}"

class Fee(models.Model):

    PAYMENT_STATUS = [
        ('Paid', 'Paid'),
        ('Partial', 'Partial'),
        ('Pending', 'Pending'),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='fees',
        null=True,
        blank=True
    )

    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    paid_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    due_date = models.DateField()

    payment_date = models.DateField(
        null=True,
        blank=True
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default='Pending'
    )

    def balance_amount(self):
        return self.total_amount - self.paid_amount

    def __str__(self):
        return f"{self.student.full_name} - Fees"

class Book(models.Model):
    book_id = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=100)
    category = models.CharField(max_length=100)
    publisher = models.CharField(max_length=100, blank=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.book_id} - {self.title}"

class BookIssue(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name='issues'
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='book_issues'
    )
    issue_date = models.DateField()
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    is_returned = models.BooleanField(default=False)
    fine_amount = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0
    )

    def __str__(self):
        return f"{self.book.title} - {self.student.full_name}"

class Notification(models.Model):

    AUDIENCE_CHOICES = [
        ('All', 'All'),
        ('Students', 'Students'),
        ('Faculty', 'Faculty'),
        ('Parents', 'Parents'),
    ]

    title = models.CharField(max_length=200)

    message = models.TextField()

    audience = models.CharField(
        max_length=20,
        choices=AUDIENCE_CHOICES,
        default='All'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Parent(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='parent_profile'
    )

    full_name = models.CharField(max_length=100, null=True, blank=True)
    email = models.EmailField(unique=True, null=True, blank=True)
    phone = models.CharField(max_length=15, null=True, blank=True)
    
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='parents',
        null=True,
        blank=True
        )
    
    relationship = models.CharField(
        max_length=20,
        choices=[
            ('Father', 'Father'),
            ('Mother', 'Mother'),
            ('Guardian', 'Guardian'),
        ]
    )

    def __str__(self):
        if self.student:
            return f"{self.full_name or 'Parent'} - {self.student.full_name}"
        return self.full_name or "Parent"

class FacultyAttendance(models.Model):
    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )

    date = models.DateField()

    status = models.CharField(
        max_length=10,
        choices=[
            ('Present', 'Present'),
            ('Absent', 'Absent'),
            ('Late', 'Late'),
        ],
        default='Present'
    )

    remarks = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ('faculty', 'date')
        ordering = ['-date']

    def __str__(self):
        return f"{self.faculty.full_name} - {self.date} - {self.status}"
class LeaveRequest(models.Model):
    """Leave request for exactly one student or faculty profile."""
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]
    LEAVE_TYPE_CHOICES = [
        ('Personal', 'Personal'),
        ('Medical', 'Medical'),
        ('Academic', 'Academic'),
        ('Other', 'Other'),
    ]

    student = models.ForeignKey(
        Student, null=True, blank=True, on_delete=models.CASCADE,
        related_name='leave_requests'
    )
    faculty = models.ForeignKey(
        Faculty, null=True, blank=True, on_delete=models.CASCADE,
        related_name='leave_requests'
    )
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPE_CHOICES, default='Personal')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(max_length=2000)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='reviewed_leave_requests'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_comment = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['student', 'status']),
            models.Index(fields=['faculty', 'status']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    (models.Q(student__isnull=False) & models.Q(faculty__isnull=True))
                    | (models.Q(student__isnull=True) & models.Q(faculty__isnull=False))
                ),
                name='leave_exactly_one_student_or_faculty',
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError
        if bool(self.student_id) == bool(self.faculty_id):
            raise ValidationError('A leave request must belong to exactly one student or faculty member.')
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'End date must be on or after start date.'})
        if self.status != 'Pending' and not self.reviewed_by_id:
            raise ValidationError('Approved or rejected requests must have a reviewer.')

    def __str__(self):
        applicant = self.student or self.faculty
        return f'{applicant} - {self.start_date} to {self.end_date} ({self.status})'
