EXAM RESULTS BULK UPLOAD PATCH

Files changed:
- core/bulk_utils.py: added exam result Excel template download and validated importer.
- core/urls.py: added template and upload routes.
- core/templates/core/bulk_upload.html: added Exam Results section to Bulk Upload page.
- EXAM_RESULTS_BULK_TEMPLATE.xlsx: header-only import template.

How to use:
1. Copy the contents of this SmartCampus folder over your existing project folder (keep a backup first).
2. Start Django and sign in with a staff/admin account.
3. Open /bulk-upload/ and download the Exam Results Template.
4. Fill one row per student per exam and upload the .xlsx file.

Required columns (header-based; order can be changed):
student_id, exam_name, subject, exam_date, total_marks, marks_obtained, remarks

Rules:
- Student ID must already exist.
- A new Examination is created automatically for a new exam_name + subject pair.
- For an existing exam_name + subject, exam_date and total_marks must match.
- Marks must be whole numbers from 0 through total_marks.
- Duplicate existing results are skipped and reported; they are not overwritten.
- Grade and percentage use the existing ExamResult model methods.
- No model/schema changes; no migration required.

Verification:
- Python syntax compilation passed for modified Python files.
- Django runtime checks, MySQL integration, browser/UI and live upload tests were NOT run here because Django is not installed in this execution environment. Back up your project/database and test locally.
