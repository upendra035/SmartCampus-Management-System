from django.urls import path
from . import views
from . import bulk_utils

urlpatterns = [
    # Admin URLs
    path('admin/analytics/', views.admin_analytics, name='admin_analytics'),
    path('admin/reports/export/', views.report_export, name='report_export'),

    # General URLs
    path('', views.home, name='home'),
    path('leave/', views.leave_request_portal, name='leave_request_portal'),
    path('account/password/change/', views.account_password_change, name='account_password_change'),

    # Leave Management
    path('admin/leave-requests/', views.leave_review_list, name='leave_review_list'),
    path('admin/leave-requests/<int:leave_id>/review/', views.leave_review_action, name='leave_review_action'),

    # Student Management
    path('students/', views.student_list, name='student_list'),
    path('students/add/', views.add_student, name='add_student'),
    path('students/<int:student_id>/account/', views.student_account_setup, name='student_account_setup'),

    # Faculty Management
    path('faculty/', views.faculty_list, name='faculty_list'),
    path('faculty/add/', views.add_faculty, name='add_faculty'),
    path('faculty/<int:faculty_id>/account/', views.faculty_account_setup, name='faculty_account_setup'),

    # Attendance
    path('attendance/', views.attendance_list, name='attendance_list'),
    path('attendance/add/', views.add_attendance, name='add_attendance'),

    # Examinations
    path('examinations/', views.examination_list, name='examination_list'),
    path('examinations/add/', views.add_examination, name='add_examination'),

    # Results
    path('results/', views.result_list, name='result_list'),
    path('results/add/', views.add_result, name='add_result'),
    path('results/<int:result_id>/edit/', views.edit_result, name='edit_result'),

    # Timetable
    path('timetable/', views.timetable_list, name='timetable_list'),
    path('timetable/add/', views.add_timetable, name='add_timetable'),

    # Fees
    path('fees/', views.fees_list, name='fees_list'),
    path('fees/add/', views.add_fee, name='add_fee'),

    # Library
    path('library/', views.book_list, name='book_list'),
    path('library/add/', views.add_book, name='add_book'),
    path('library/issue/', views.issue_book, name='issue_book'),
    path('library/issued/', views.issued_books, name='issued_books'),
    path('library/return/<int:issue_id>/', views.return_book, name='return_book'),

    # Notifications
    path('notifications/add/', views.add_notification, name='add_notification'),
    path('notifications/', views.notification_list, name='notification_list'),
    path('notifications/delete/<int:notification_id>/', views.delete_notification, name='delete_notification'),

    # Parent Management
    path('parents/add/', views.add_parent, name='add_parent'),
    path('parents/', views.parent_list, name='parent_list'),
    path('parents/<int:parent_id>/account/', views.parent_account_setup, name='parent_account_setup'),

    # Student Portal
    path('student/login/', views.student_login, name='student_login'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/logout/', views.student_logout, name='student_logout'),

    # Parent Portal
    path('parent/login/', views.parent_login, name='parent_login'),
    path('parent/dashboard/', views.parent_dashboard, name='parent_dashboard'),
    path('parent/logout/', views.parent_logout, name='parent_logout'),

    # Faculty Portal
    path('faculty/login/', views.faculty_login, name='faculty_login'),
    path('faculty/dashboard/', views.faculty_dashboard, name='faculty_dashboard'),
    path('faculty/profile/', views.faculty_profile, name='faculty_profile'),
    path('faculty/students/', views.faculty_students, name='faculty_students'),
    path('faculty/timetable/', views.faculty_timetable, name='faculty_timetable'),
    path('faculty/attendance/', views.faculty_attendance, name='faculty_attendance'),
    path('faculty/attendance-records/', views.faculty_attendance_records, name='faculty_attendance_records'),
    path('faculty/marks-entry/', views.faculty_marks_entry, name='faculty_marks_entry'),
    path('faculty/results/', views.faculty_results, name='faculty_results'),
    path('faculty/logout/', views.faculty_logout, name='faculty_logout'),
    path('faculty/my-attendance/', views.faculty_my_attendance, name='faculty_my_attendance'),

    # Admin Faculty Attendance
    path('faculty-attendance/mark/', views.admin_faculty_attendance, name='admin_faculty_attendance'),

    
    # Bulk Upload Template Downloads
    path(
        'bulk-upload/student-template/',
        bulk_utils.download_student_template,
        name='download_student_template'
    ),
    path(
        'bulk-upload/faculty-template/',
        bulk_utils.download_faculty_template,
        name='download_faculty_template'
    ),
    path('bulk-upload/student-attendance-template/', bulk_utils.download_student_attendance_template, name='download_student_attendance_template'),
    path('bulk-upload/faculty-attendance-template/', bulk_utils.download_faculty_attendance_template, name='download_faculty_attendance_template'),
    path('bulk-upload/parent-template/', bulk_utils.download_parent_template, name='download_parent_template'),
    path('bulk-upload/book-template/', bulk_utils.download_book_template, name='download_book_template'),
    path('bulk-upload/exam-results-template/', bulk_utils.download_exam_result_template, name='download_exam_result_template'),
    path('bulk-upload/fees-template/', bulk_utils.download_fee_template, name='download_fee_template'),
    path('bulk-upload/timetable-template/', bulk_utils.download_timetable_template, name='download_timetable_template'),

    # Bulk Import URLs
    path(
        'bulk-upload/students/',
        bulk_utils.bulk_upload_students,
        name='bulk_upload_students'
    ),
    
    path(
        'bulk-upload/faculty/',
        bulk_utils.bulk_upload_faculty,
        name='bulk_upload_faculty'
    ),
    path('bulk-upload/student-attendance/', bulk_utils.bulk_upload_student_attendance, name='bulk_upload_student_attendance'),
    path('bulk-upload/faculty-attendance/', bulk_utils.bulk_upload_faculty_attendance, name='bulk_upload_faculty_attendance'),
    path('bulk-upload/parents/', bulk_utils.bulk_upload_parents, name='bulk_upload_parents'),
    path('bulk-upload/books/', bulk_utils.bulk_upload_books, name='bulk_upload_books'),
    path('bulk-upload/exam-results/', bulk_utils.bulk_upload_exam_results, name='bulk_upload_exam_results'),
    path('bulk-upload/fees/', bulk_utils.bulk_upload_fees, name='bulk_upload_fees'),
    path('bulk-upload/timetable/', bulk_utils.bulk_upload_timetable, name='bulk_upload_timetable'),

    path('bulk-upload/', views.bulk_upload_page, name='bulk_upload_page'),
]