from django.contrib import admin
from django import forms

from .models import (
    Student,
    Faculty,
    Attendance,
    Examination,
    ExamResult,
    UserProfile,
    Timetable,
    Fee,
    BookIssue,
    Book,
    Notification,
    Parent,
    FacultyAttendance,
    Department,
)


# ==============================
# DEPARTMENT DROPDOWN FIELD
# ==============================

class DepartmentChoiceField(forms.ChoiceField):

    def __init__(self, *args, **kwargs):
        departments = Department.objects.all().order_by('name')

        choices = [
            (dept.name, dept.name)
            for dept in departments
        ]

        super().__init__(*args, choices=choices, **kwargs)


# ==============================
# STUDENT FORM
# ==============================

class StudentAdminForm(forms.ModelForm):

    department = DepartmentChoiceField()

    class Meta:
        model = Student
        fields = '__all__'


# ==============================
# FACULTY FORM
# ==============================

class FacultyAdminForm(forms.ModelForm):

    department = DepartmentChoiceField()

    class Meta:
        model = Faculty
        fields = '__all__'


# ==============================
# DEPARTMENT ADMIN
# ==============================

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):

    list_display = ('name',)
    search_fields = ('name',)


# ==============================
# EXAMINATION ADMIN
# ==============================

admin.site.register(Examination)
admin.site.register(ExamResult)


# ==============================
# STUDENT ADMIN
# ==============================

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):

    form = StudentAdminForm

    list_display = (
        'student_id',
        'full_name',
        'email',
        'department',
        'phone',
        'year',
    )

    search_fields = (
        'student_id',
        'full_name',
        'email',
    )

    list_filter = (
        'department',
        'year',
    )


# ==============================
# FACULTY ADMIN
# ==============================

@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):

    form = FacultyAdminForm

    list_display = (
        'faculty_id',
        'full_name',
        'email',
        'phone',
        'department',
        'subject',
        'qualification',
    )

    search_fields = (
        'faculty_id',
        'full_name',
        'email',
    )

    list_filter = (
        'department',
    )


# ==============================
# FACULTY ATTENDANCE ADMIN
# ==============================

@admin.register(FacultyAttendance)
class FacultyAttendanceAdmin(admin.ModelAdmin):

    list_display = (
        'faculty',
        'date',
        'status',
        'remarks',
    )

    list_filter = (
        'date',
        'status',
        'faculty__department',
    )

    search_fields = (
        'faculty__faculty_id',
        'faculty__full_name',
    )

    ordering = ('-date',)

    def save_model(self, request, obj, form, change):

        FacultyAttendance.objects.update_or_create(
            faculty=obj.faculty,
            date=obj.date,
            defaults={
                'status': obj.status,
                'remarks': obj.remarks,
            }
        )


# ==============================
# STUDENT ATTENDANCE ADMIN
# ==============================

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'date',
        'status',
        'remarks',
    )

    list_filter = (
        'date',
        'status',
    )

    search_fields = (
        'student__student_id',
        'student__full_name',
    )

    date_hierarchy = 'date'


# ==============================
# USER PROFILE ADMIN
# ==============================

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'role',
        'phone',
    )

    list_filter = (
        'role',
    )

    search_fields = (
        'user__username',
        'user__email',
    )


# ==============================
# TIMETABLE ADMIN
# ==============================

@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):

    list_display = (
        'department',
        'year',
        'section',
        'subject',
        'faculty',
        'day',
        'start_time',
        'end_time',
        'room_number',
    )

    list_filter = (
        'department',
        'year',
        'day',
    )

    search_fields = (
        'subject',
        'department',
    )


# ==============================
# FEE ADMIN
# ==============================

@admin.register(Fee)
class FeeAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'total_amount',
        'paid_amount',
        'due_date',
        'payment_status',
    )

    list_filter = (
        'payment_status',
    )

    search_fields = (
        'student__full_name',
    )


# ==============================
# BOOK ADMIN
# ==============================

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):

    list_display = (
        'book_id',
        'title',
        'author',
        'category',
        'total_copies',
        'available_copies',
    )

    search_fields = (
        'book_id',
        'title',
        'author',
    )

    list_filter = (
        'category',
    )


# ==============================
# BOOK ISSUE ADMIN
# ==============================

@admin.register(BookIssue)
class BookIssueAdmin(admin.ModelAdmin):

    list_display = (
        'book',
        'student',
        'issue_date',
        'due_date',
        'return_date',
        'is_returned',
        'fine_amount',
    )

    list_filter = (
        'is_returned',
        'issue_date',
    )

    search_fields = (
        'book__title',
        'student__full_name',
    )


# ==============================
# NOTIFICATION ADMIN
# ==============================

admin.site.register(Notification)


# ==============================
# PARENT ADMIN
# ==============================

admin.site.register(Parent)