# SmartCampus Management System

A Django and MySQL campus management project for educational institutions in India. SmartCampus centralises academic and administrative workflows through role-based portals.

## Features

- Admin, student, faculty and parent portals with linked login accounts.
- Student and faculty management, attendance and leave requests.
- Examination results and faculty marks entry.
- Fees management and Excel bulk imports.
- Timetable management with classroom conflict validation.
- Library book issues and returns, notifications, analytics and CSV reports.
- Indian English localisation and Asia/Kolkata time zone.

## Technology stack

Python, Django, MySQL, PyMySQL, openpyxl, HTML, CSS and JavaScript.

## Architecture

Browser → Django URL routes and views → Django ORM → MySQL. Django templates render the portals; openpyxl processes Excel uploads. The `core` app contains business logic, models, templates and migrations; `config` contains project settings. `docs` contains the static project website and maintenance notes.

## Local installation (Windows PowerShell)

Install Python 3.10 or newer and MySQL. Open the directory containing `manage.py`.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Create an empty MySQL database named `smart_campus` for a new installation. Edit `.env` with your own database credentials and a unique Django secret key. For an existing installation, retain your existing `.env` and back up the database before migrations.

```powershell
python manage.py check
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Create or link portal accounts from the relevant management pages. Students use their student ID, faculty use their faculty ID, and parents use their registered email address.

## Bulk upload

Download the templates from the staff Bulk Upload page. Register student and faculty master records first. Use actual registered IDs and avoid overlapping classroom, faculty and class bookings. Upload a shared timetable only once. Private spreadsheets and database exports are deliberately excluded from this public package.

## Testing

```powershell
python manage.py test core
```

Python syntax was checked for this publishing package. Live Django/MySQL tests and production security review remain pending. The static project website is informational, not a hosted Django application.

## Project website

Enable GitHub Pages from the repository settings using the `main` branch and `/docs` folder. The page includes a search-friendly title and description. Search engine indexing is not guaranteed.

## Licence and contributions

No open-source licence has been selected yet. Public visibility does not itself grant permission to reuse the code. Review asset rights and choose a licence before inviting reuse.
