from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Student, Faculty, Examination, ExamResult, Attendance, Fee, Book, LeaveRequest, Parent, Department, FacultyAttendance

User = get_user_model()


class AdminReportTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="auditadmin", password="SafePass123!", is_staff=True)
        self.client.login(username="auditadmin", password="SafePass123!")
        Student.objects.create(student_id="ST001", full_name="Asha Rao", email="asha@example.test", department="CSE", phone="9999999999", year=2)
        Student.objects.create(student_id="ST002", full_name="Bala Kumar", email="bala@example.test", department="ECE", phone="8888888888", year=1)
        Faculty.objects.create(faculty_id="FC001", full_name="Dr Rao", email="faculty@example.test", phone="7777777777", department="CSE", subject="Python", qualification="MSc")

    def test_student_search_filter_page_renders(self):
        response = self.client.get(reverse("student_list"), {"q": "Asha", "department": "CSE"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Asha Rao")
        self.assertNotContains(response, "Bala Kumar")

    def test_faculty_filter_page_renders(self):
        response = self.client.get(reverse("faculty_list"), {"q": "Python", "department": "CSE"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dr Rao")

    def test_analytics_staff_only(self):
        response = self.client.get(reverse("admin_analytics"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin Dashboard")

    def test_csv_student_export(self):
        response = self.client.get(reverse("report_export"), {"type": "students"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertIn(b"ST001", response.content)

    def test_report_requires_staff(self):
        self.client.logout()
        response = self.client.get(reverse("admin_analytics"))
        self.assertNotEqual(response.status_code, 200)

    def test_add_result_page_template_exists(self):
        response = self.client.get(reverse('add_result'))
        self.assertEqual(response.status_code, 200)


class LeaveWorkflowTests(TestCase):
    def setUp(self):
        self.student_user = User.objects.create_user(username='leave_student', password='StudentPass123!')
        self.student = Student.objects.create(
            user=self.student_user, student_id='LST001', full_name='Leave Student',
            email='leave-student@example.test', department='CSE', phone='9999999990', year=2,
        )
        self.staff = User.objects.create_user(username='leave_staff', password='StaffPass123!', is_staff=True)

    def test_student_can_submit_and_view_own_request(self):
        self.client.force_login(self.student_user)
        response = self.client.post(reverse('leave_request_portal'), {
            'leave_type': 'Medical', 'start_date': '2026-12-01',
            'end_date': '2026-12-02', 'reason': 'Medical appointment',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(LeaveRequest.objects.filter(student=self.student, status='Pending').count(), 1)
        self.assertContains(response, 'Pending')

    def test_invalid_date_range_is_not_saved(self):
        self.client.force_login(self.student_user)
        response = self.client.post(reverse('leave_request_portal'), {
            'leave_type': 'Personal', 'start_date': '2026-12-03',
            'end_date': '2026-12-01', 'reason': 'Family work',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(LeaveRequest.objects.count(), 0)
        self.assertContains(response, 'End date must be on or after start date')

    def test_staff_can_review_pending_request(self):
        leave = LeaveRequest.objects.create(
            student=self.student, leave_type='Personal', start_date='2026-12-01',
            end_date='2026-12-01', reason='Family work',
        )
        self.client.force_login(self.staff)
        response = self.client.post(reverse('leave_review_action', args=[leave.pk]), {
            'decision': 'Approved', 'review_comment': 'Approved for one day',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'Approved')
        self.assertEqual(leave.reviewed_by, self.staff)
        self.assertEqual(leave.review_comment, 'Approved for one day')

    def test_non_staff_cannot_access_review_page(self):
        self.client.force_login(self.student_user)
        response = self.client.get(reverse('leave_review_list'))
        self.assertNotEqual(response.status_code, 200)

    def test_student_only_sees_own_leave_requests(self):
        other_user = User.objects.create_user(username='other_leave_student', password='StudentPass123!')
        other = Student.objects.create(
            user=other_user, student_id='LST002', full_name='Other Student',
            email='other-leave-student@example.test', department='ECE', phone='9999999991', year=1,
        )
        LeaveRequest.objects.create(student=self.student, leave_type='Personal', start_date='2026-12-01', end_date='2026-12-01', reason='Own request')
        LeaveRequest.objects.create(student=other, leave_type='Personal', start_date='2026-12-01', end_date='2026-12-01', reason='Other request')
        self.client.force_login(self.student_user)
        response = self.client.get(reverse('leave_request_portal'))
        self.assertContains(response, 'Own request')
        self.assertNotContains(response, 'Other request')

    def test_faculty_can_submit_leave_request(self):
        faculty_user = User.objects.create_user(username='leave_faculty', password='FacultyPass123!')
        faculty = Faculty.objects.create(
            user=faculty_user, faculty_id='LFC001', full_name='Leave Faculty',
            email='leave-faculty@example.test', phone='9999999992', department='CSE',
            subject='Python', qualification='MSc',
        )
        self.client.force_login(faculty_user)
        response = self.client.post(reverse('leave_request_portal'), {
            'leave_type': 'Medical', 'start_date': '2026-12-05',
            'end_date': '2026-12-05', 'reason': 'Doctor visit',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(LeaveRequest.objects.filter(faculty=faculty, status='Pending').exists())

    def test_authenticated_user_can_change_password(self):
        self.client.force_login(self.student_user)
        response = self.client.post(reverse('account_password_change'), {
            'old_password': 'StudentPass123!',
            'new_password1': 'CampusSecureNewPass987!',
            'new_password2': 'CampusSecureNewPass987!',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.student_user.refresh_from_db()
        self.assertTrue(self.student_user.check_password('CampusSecureNewPass987!'))


class PortalAndResultFeatureTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='portaladmin', password='PortalAdminPass123!', is_staff=True)
        self.student_user = User.objects.create_user(username='portal_student', password='StudentPortalPass123!')
        self.student = Student.objects.create(
            user=self.student_user, student_id='PRT001', full_name='Portal Student',
            email='portal-student@example.test', department='CSE', phone='9999999900', year=1,
        )

    def test_parent_email_login(self):
        parent_user = User.objects.create_user(
            username='parent-login@example.test', email='parent-login@example.test',
            password='CobaltRiver!7832',
        )
        Parent.objects.create(
            user=parent_user, full_name='Test Parent', email='parent-login@example.test',
            phone='9999999901', student=self.student, relationship='Father',
        )
        response = self.client.post(reverse('parent_login'), {
            'email': 'parent-login@example.test', 'password': 'CobaltRiver!7832', 'confirm_password': 'CobaltRiver!7832',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('parent_dashboard'))

    def test_staff_can_create_parent_login_from_add_parent_form(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('add_parent'), {
            'full_name': 'New Parent', 'email': 'new-parent@example.test',
            'phone': '9999999902', 'student': self.student.pk, 'relationship': 'Mother',
            'password': 'CobaltRiver!7832', 'confirm_password': 'CobaltRiver!7832',
        })
        self.assertEqual(response.status_code, 302)
        parent = Parent.objects.get(email='new-parent@example.test')
        self.assertIsNotNone(parent.user)
        self.assertTrue(parent.user.check_password('CobaltRiver!7832'))

    def test_student_create_form_creates_linked_login(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('add_student'), {
            'student_id': 'NEWST001', 'full_name': 'New Student',
            'email': 'new-student@example.test', 'department': 'CSE',
            'phone': '9999999903', 'year': '1', 'password': 'CobaltRiver!7832', 'confirm_password': 'CobaltRiver!7832',
        })
        self.assertEqual(response.status_code, 302)
        created = Student.objects.get(student_id='NEWST001')
        self.assertIsNotNone(created.user)
        self.assertTrue(created.user.check_password('CobaltRiver!7832'))

    def test_result_edit_updates_marks_and_remarks(self):
        exam = Examination.objects.create(exam_name='Mid 1', subject='Python', exam_date='2026-12-01', total_marks=50)
        result = ExamResult.objects.create(student=self.student, examination=exam, marks_obtained=20, remarks='Old')
        self.client.force_login(self.admin)
        response = self.client.post(reverse('edit_result', args=[result.pk]), {
            'student': self.student.pk, 'examination': exam.pk,
            'marks_obtained': '45', 'remarks': 'Updated',
        })
        self.assertEqual(response.status_code, 302)
        result.refresh_from_db()
        self.assertEqual(result.marks_obtained, 45)
        self.assertEqual(result.remarks, 'Updated')

    def test_results_list_groups_mid_and_semester_and_shows_edit(self):
        mid = Examination.objects.create(exam_name='Mid 1', subject='Python', exam_date='2026-12-01', total_marks=50)
        sem = Examination.objects.create(exam_name='Semester 1', subject='DBMS', exam_date='2026-12-10', total_marks=100)
        ExamResult.objects.create(student=self.student, examination=mid, marks_obtained=40)
        ExamResult.objects.create(student=self.student, examination=sem, marks_obtained=85)
        self.client.force_login(self.admin)
        response = self.client.get(reverse('result_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Mid Examinations')
        self.assertContains(response, 'Semester Examinations')
        self.assertContains(response, 'Edit')

    def test_leave_request_must_have_exactly_one_applicant(self):
        from django.core.exceptions import ValidationError
        leave = LeaveRequest(
            student=self.student, faculty=None, leave_type='Personal',
            start_date='2026-12-01', end_date='2026-12-01', reason='Test',
        )
        leave.full_clean()
        leave.faculty = Faculty.objects.create(
            faculty_id='PFC001', full_name='Test Faculty', email='test-faculty@example.test',
            phone='9999999904', department='CSE', subject='Python', qualification='MSc',
        )
        with self.assertRaises(ValidationError):
            leave.full_clean()

    def test_staff_can_set_up_login_for_existing_student_without_user(self):
        existing = Student.objects.create(
            student_id='OLDST001', full_name='Existing Student', email='existing-student@example.test',
            department='ECE', phone='9999999905', year=2,
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse('student_account_setup', args=[existing.pk]), {
            'password': 'CobaltRiver!7832', 'confirm_password': 'CobaltRiver!7832',
        })
        self.assertEqual(response.status_code, 302)
        existing.refresh_from_db()
        self.assertIsNotNone(existing.user)
        self.assertEqual(existing.user.username, existing.student_id)
        self.assertTrue(existing.user.check_password('CobaltRiver!7832'))

    def test_staff_can_set_up_login_for_existing_faculty_without_user(self):
        existing = Faculty.objects.create(
            faculty_id='OLDFC001', full_name='Existing Faculty', email='existing-faculty@example.test',
            phone='9999999906', department='CSE', subject='Python', qualification='MSc',
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse('faculty_account_setup', args=[existing.pk]), {
            'password': 'CobaltRiver!7832', 'confirm_password': 'CobaltRiver!7832',
        })
        self.assertEqual(response.status_code, 302)
        existing.refresh_from_db()
        self.assertIsNotNone(existing.user)
        self.assertEqual(existing.user.username, existing.faculty_id)
        self.assertTrue(existing.user.check_password('CobaltRiver!7832'))

    def test_staff_can_set_up_login_for_existing_parent_without_user(self):
        existing = Parent.objects.create(
            full_name='Existing Parent', email='existing-parent@example.test',
            phone='9999999907', student=self.student, relationship='Guardian',
        )
        self.client.force_login(self.admin)
        response = self.client.post(reverse('parent_account_setup', args=[existing.pk]), {
            'password': 'CobaltRiver!7832', 'confirm_password': 'CobaltRiver!7832',
        })
        self.assertEqual(response.status_code, 302)
        existing.refresh_from_db()
        self.assertIsNotNone(existing.user)
        self.assertEqual(existing.user.username, existing.email)
        self.assertTrue(existing.user.check_password('CobaltRiver!7832'))

    def test_faculty_marks_entry_prefills_and_updates_existing_marks(self):
        faculty_user = User.objects.create_user(username='marks_faculty', password='CobaltRiver!7832')
        faculty = Faculty.objects.create(
            user=faculty_user, faculty_id='MARKFC01', full_name='Marks Faculty',
            email='marks-faculty@example.test', phone='9999999908', department='CSE',
            subject='Python', qualification='MSc',
        )
        exam = Examination.objects.create(exam_name='Mid 1', subject='Python', exam_date='2026-12-01', total_marks=50)
        existing = ExamResult.objects.create(student=self.student, examination=exam, marks_obtained=25, remarks='Initial')
        self.client.force_login(faculty_user)
        response = self.client.get(reverse('faculty_marks_entry'), {'examination': exam.pk})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '25')
        response = self.client.post(reverse('faculty_marks_entry'), {
            'examination': exam.pk, f'marks_{self.student.pk}': '48',
            f'remarks_{self.student.pk}': 'Changed',
        })
        self.assertEqual(response.status_code, 302)
        existing.refresh_from_db()
        self.assertEqual(existing.marks_obtained, 48)
        self.assertEqual(existing.remarks, 'Changed')

    def test_student_dashboard_displays_mid_and_semester_results_in_groups(self):
        mid = Examination.objects.create(exam_name='Mid 2', subject='Python', exam_date='2026-12-02', total_marks=50)
        sem = Examination.objects.create(exam_name='Sem 1', subject='DBMS', exam_date='2026-12-20', total_marks=100)
        ExamResult.objects.create(student=self.student, examination=mid, marks_obtained=44)
        ExamResult.objects.create(student=self.student, examination=sem, marks_obtained=88)
        self.client.force_login(self.student_user)
        response = self.client.get(reverse('student_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Mid Examinations')
        self.assertContains(response, 'Semester Examinations')
        self.assertContains(response, 'DBMS')

    def test_parent_dashboard_displays_exam_groups_for_linked_student(self):
        parent_user = User.objects.create_user(
            username='group-parent@example.test', email='group-parent@example.test',
            password='CobaltRiver!7832',
        )
        Parent.objects.create(
            user=parent_user, full_name='Group Parent', email='group-parent@example.test',
            phone='9999999909', student=self.student, relationship='Father',
        )
        mid = Examination.objects.create(exam_name='Mid 1', subject='Python', exam_date='2026-12-01', total_marks=50)
        sem = Examination.objects.create(exam_name='Semester 1', subject='DBMS', exam_date='2026-12-20', total_marks=100)
        ExamResult.objects.create(student=self.student, examination=mid, marks_obtained=40)
        ExamResult.objects.create(student=self.student, examination=sem, marks_obtained=90)
        response = self.client.post(reverse('parent_login'), {
            'email': 'group-parent@example.test', 'password': 'CobaltRiver!7832',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Mid Examinations')
        self.assertContains(response, 'Semester Examinations')
        self.assertContains(response, 'DBMS')


class BulkUploadFeatureTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username='bulkstaff', password='BulkStaffPass123!', is_staff=True)
        self.client.force_login(self.staff)
        for dept in ['CSE', 'ECE', 'MECH', 'CIVIL', 'IT', 'AIML', 'DS', 'MCA', 'MBA', 'EEE']:
            Department.objects.get_or_create(name=dept)
        Student.objects.create(student_id='BULKST001', full_name='Existing Bulk Student', email='existingbulk@example.test', department='CSE', phone='9000000000', year=1)
        Faculty.objects.create(faculty_id='BULKFC001', full_name='Existing Bulk Faculty', email='existingfacultybulk@example.test', department='CSE', phone='9000000001', subject='Python', qualification='MTech')

    def _xlsx_upload(self, headers, rows, name='bulk.xlsx'):
        from io import BytesIO
        from openpyxl import Workbook
        wb=Workbook(); ws=wb.active; ws.append(headers)
        for row in rows: ws.append(row)
        stream=BytesIO(); wb.save(stream); stream.seek(0)
        from django.core.files.uploadedfile import SimpleUploadedFile
        return SimpleUploadedFile(name,stream.read(),content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    def test_student_import_maps_friendly_department_and_skips_blank_row(self):
        upload=self._xlsx_upload(['student_id','full_name','email','department','phone','year'],[
            ['BULKST002','Mapped Student','mapped@example.test','Computer Science','9000000002',1],
            [None,None,None,None,None,None],
        ])
        response=self.client.post(reverse('bulk_upload_students'),{'upload_file':upload},follow=True)
        self.assertEqual(response.status_code,200)
        self.assertTrue(Student.objects.filter(student_id='BULKST002',department='CSE').exists())

    def test_student_import_duplicate_id_does_not_create_record(self):
        upload=self._xlsx_upload(['student_id','full_name','email','department','phone','year'],[
            ['BULKST001','Duplicate','duplicate@example.test','CSE','9000000003',1],
        ])
        self.client.post(reverse('bulk_upload_students'),{'upload_file':upload},follow=True)
        self.assertEqual(Student.objects.filter(student_id='BULKST001').count(),1)

    def test_faculty_import_maps_mechanical_department(self):
        upload=self._xlsx_upload(['faculty_id','full_name','email','department','phone','subject','qualification'],[
            ['BULKFC002','Mapped Faculty','mappedfaculty@example.test','Mechanical','9000000004','Design','MTech'],
        ])
        self.client.post(reverse('bulk_upload_faculty'),{'upload_file':upload},follow=True)
        self.assertTrue(Faculty.objects.filter(faculty_id='BULKFC002',department='MECH').exists())

    def test_student_attendance_bulk_import(self):
        student=Student.objects.create(student_id='BULKST003',full_name='Attendance Student',email='attendancebulk@example.test',department='CSE',phone='9000000005',year=2)
        upload=self._xlsx_upload(['student_id','date','status','remarks'],[
            [student.student_id,'2026-12-01','Present','Imported test'],
        ])
        self.client.post(reverse('bulk_upload_student_attendance'),{'upload_file':upload},follow=True)
        self.assertTrue(Attendance.objects.filter(student=student,date='2026-12-01',status='Present').exists())

    def test_faculty_attendance_bulk_import(self):
        faculty=Faculty.objects.create(faculty_id='BULKFC003',full_name='Attendance Faculty',email='facultyattendancebulk@example.test',department='CSE',phone='9000000006',subject='DBMS',qualification='MTech')
        upload=self._xlsx_upload(['faculty_id','date','status','remarks'],[
            [faculty.faculty_id,'2026-12-01','Late','Imported test'],
        ])
        self.client.post(reverse('bulk_upload_faculty_attendance'),{'upload_file':upload},follow=True)
        self.assertTrue(FacultyAttendance.objects.filter(faculty=faculty,date='2026-12-01',status='Late').exists())

    def test_parent_bulk_import_links_student(self):
        upload=self._xlsx_upload(['full_name','email','phone','student_id','relationship'],[
            ['Bulk Parent','bulkparent@example.test','9000000007','BULKST001','Father'],
        ])
        self.client.post(reverse('bulk_upload_parents'),{'upload_file':upload},follow=True)
        self.assertTrue(Parent.objects.filter(email='bulkparent@example.test',student__student_id='BULKST001').exists())

    def test_book_bulk_import(self):
        upload=self._xlsx_upload(['book_id','title','author','category','publisher','total_copies'],[
            ['BULKBK001','Bulk Test Book','Test Author','Computing','Test Press',3],
        ])
        self.client.post(reverse('bulk_upload_books'),{'upload_file':upload},follow=True)
        self.assertTrue(Book.objects.filter(book_id='BULKBK001',total_copies=3,available_copies=3).exists())
