# Local Verification Checklist (must be run on Windows with your MySQL database)

## Before replacing your project
- [ ] Back up current project folder.
- [ ] Back up MySQL `smart_campus` database.
- [ ] Extract this ZIP into a separate test folder first; don't overwrite your working project until test steps pass.
- [ ] Copy `.env.example` to `.env`; set your MySQL root (or dedicated user) password.

## Setup/check
- [ ] Activate the virtual environment and `pip install -r requirements.txt`.
- [ ] Confirm the MySQL database exists and credentials are correct.
- [ ] `python manage.py migrate` (review output; there are no model changes in this patch).
- [ ] `python manage.py check`.
- [ ] `python manage.py test core`.
- [ ] `python manage.py runserver`; sign in with staff/admin account.

## Feature checks
- [ ] Homepage cards/links for Students, Faculty, Attendance, Exams, Results, Timetable, Fees, Library, Notifications, Parents, Bulk Upload, Analytics and Leave Review open correctly.
- [ ] Student and Faculty bulk uploads: template download, empty rows ignored, department alias mapping (Computer Science -> CSE, Electronics -> ECE, Mechanical -> MECH), duplicate IDs/emails show row errors.
- [ ] Student Attendance upload: first upload creates rows; repeat same ID/date updates record; invalid status/date and unknown student show row-level error.
- [ ] Faculty Attendance upload: same create/update/error checks.
- [ ] Parent upload: profile linked to student; duplicate email and invalid student are reported; parent login is set up separately by staff.
- [ ] Book upload: creates book rows with available copies equal to total; duplicate book IDs and invalid copies reported.
- [ ] Parent portal only shows its linked student; verify with separate parent/student accounts.
- [ ] Timetable, exams/results, fees, notifications, library issue/return and leave request/review are exercised with sample records.

## Sample data order
1. StudentsBulkUpload
2. FacultyBulkUpload
3. ParentsBulkUpload
4. StudentAttendanceUpload and FacultyAttendanceUpload
5. BooksBulkUpload

Other workbook sheets are reference data for manual module entry, not import sheets.
