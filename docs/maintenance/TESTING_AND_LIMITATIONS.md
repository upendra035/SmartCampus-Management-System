# Verification and remaining limitations

## Checks performed in this environment
- Extracted and inspected the uploaded project ZIP and relevant application files.
- Python syntax compilation: passed for all 38 `.py` files.
- Reviewed model field definitions, URL registrations, existing parent authentication logic, settings, and current bulk upload patterns.
- Confirmed the project contains the campus background photograph and existing shared campus CSS.
- Verified that new route names are registered in `core/urls.py` and referenced by the Bulk Upload template.
- Attempted dependency installation; blocked because this execution environment cannot reach the package index.

## Not run / must be run on Windows with dependencies and MySQL
```powershell
python manage.py check
python manage.py check --deploy
python manage.py showmigrations core
python manage.py migrate --plan
python manage.py test core
python manage.py runserver
```
Back up the database before applying any pending migrations. No migrations were added by this patch and no live database was accessed.

## Manual acceptance tests still required
1. Download both new templates and open them in Excel.
2. Upload valid and invalid Fees rows; verify duplicate and row-level results.
3. Upload valid and invalid Timetable rows; verify faculty, classroom, and class overlap conflicts.
4. Test parent login with an existing linked parent account and test the account setup flow for an unlinked parent.
5. Smoke-test each existing management page and role-specific dashboard against the real local database.
6. Verify MySQL connectivity, migrations, and browser rendering on the target Windows environment.

## Important data-model limitations
The existing Fee model has no fee type field. The existing Timetable model has no separate class, semester, classroom, or subject relationship. This patch does not invent fields or alter the schema; see README.md for the exact mappings used.
