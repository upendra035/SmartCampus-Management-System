# SmartCampus Management System

### A Centralised Academic and Administrative Management Platform

![Python](https://img.shields.io/badge/Python-3776AB)
![Django](https://img.shields.io/badge/Django-092E20)
![MySQL](https://img.shields.io/badge/MySQL-4479A1)
![HTML5](https://img.shields.io/badge/HTML5-E34F26)
![CSS3](https://img.shields.io/badge/CSS3-1572B6)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E)
![Language](https://img.shields.io/badge/Language-English_IN-blue)

[Project Website](https://chintu1-035.github.io/SmartCampus-Management-System/)

---

## 1. Project Overview

SmartCampus Management System is a web-based academic and
administrative management platform developed using Python,
Django and MySQL.

The system is designed to simplify institutional operations
by providing a centralised platform for administrators,
students, faculty members and parents.

## 2. Project Objectives

- Digitise academic and administrative operations.
- Simplify student and faculty management.
- Maintain accurate academic and financial records.
- Manage semester-wise academic timetables.
- Reduce manual data entry through bulk Excel uploads.
- Improve communication between institutions and parents.

## 3. Key Features

| Module | Description |
|---|---|
| Administration | Centralised institutional management |
| Student Portal | Academic records, attendance and results |
| Faculty Portal | Attendance, marks entry and timetables |
| Parent Portal | Access to student academic information |
| Fee Management | Fee payments and outstanding balances |
| Timetable Management | Class scheduling and conflict validation |
| Attendance Management | Student and faculty attendance |
| Examination Management | Examinations, marks and results |
| Library Management | Book issues and returns |
| Leave Management | Leave requests and approvals |
| Notifications | Institutional announcements |
| Bulk Upload | Excel-based data imports |
| Analytics | Administrative reports and insights |

## 4. Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | Django |
| Database | MySQL |
| Frontend | HTML, CSS and JavaScript |
| Excel Processing | openpyxl |
| Database Connectivity | PyMySQL |
| Version Control | Git |
| Source Code Repository | GitHub |
| Localisation | Indian English (en-IN) |
| Time Zone | Asia/Kolkata (IST) |

## 5. System Architecture

```mermaid
flowchart TD
    A[SmartCampus Management System]
    A --> B[Admin Portal]
    A --> C[Student Portal]
    A --> D[Faculty Portal]
    A --> E[Parent Portal]
    B --> F[Django Application]
    C --> F
    D --> F
    E --> F
    F --> G[Django ORM]
    G --> H[(MySQL Database)]
    F --> I[Excel Bulk Import]
```
## Application Screenshots

### Home Page

![SmartCampus Home Page](docs/screenshots/home-page.webp)

### Academic and Administrative Modules

![Project Modules](docs/screenshots/modules.webp)

### Admin Dashboard and Reports

![Admin Dashboard](docs/screenshots/admin-dashboard.webp)

### Student Login

![Student Login](docs/screenshots/student-login.webp)

### Faculty Dashboard

![Faculty Dashboard](docs/screenshots/faculty-dashboard.webp)

### Parent Login

![Parent Login](docs/screenshots/parent-login.webp)

### Leave Request Management

![Leave Management](docs/screenshots/leave-management.webp)

### Excel Bulk Data Upload

![Bulk Upload](docs/screenshots/bulk-upload.webp)

### Notifications Management

![Notifications](docs/screenshots/notifications.webp)

### Django Administration

![Django Administration](docs/screenshots/django-admin.webp)


## 6. Project Structure

```text
SmartCampus-Management-System/
├── config/
├── core/
│   ├── migrations/
│   ├── static/
│   ├── templates/
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   └── urls.py
├── docs/
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## 7. Installation and Configuration

### Prerequisites

- Python 3.10 or above
- MySQL
- Git

### Clone the Repository

```bash
git clone https://github.com/chintu1-035/SmartCampus-Management-System.git
cd SmartCampus-Management-System
```

### Create a Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure the Database

Create a MySQL database named `smart_campus`.

```powershell
Copy-Item .env.example .env
```

Update the `.env` file with your database credentials
and a unique Django secret key.

### Run Database Migrations

```bash
python manage.py migrate
```

### Create an Administrator Account

```bash
python manage.py createsuperuser
```

### Start the Application

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

## 8. Bulk Data Management

The system supports Excel-based bulk data imports.

- Register student and faculty records before importing.
- Use valid student and faculty identifiers.
- Validate fee amounts and outstanding balances.
- Avoid overlapping classroom and faculty schedules.
- Upload each shared timetable only once.

## 9. Indian English Localisation

The application follows Indian academic conventions,
including Indian English terminology, Indian currency
formatting and Indian Standard Time.

## 10. Testing and Validation

```bash
python manage.py check
python manage.py test core
```

Python syntax validation has been completed.
Comprehensive runtime and production security
verification remain pending.

## 11. Future Enhancements

- Online fee payment integration.
- Mobile application support.
- Automated timetable generation.
- Advanced academic analytics.
- Email and SMS notifications.
- Cloud deployment.

## 12. Project Website

[SmartCampus Management System](https://chintu1-035.github.io/SmartCampus-Management-System/)

The website provides project information and documentation.
It is not a live deployment of the Django application.

## 13. Developer

**GitHub:** [chintu1-035](https://github.com/chintu1-035)

**Project Category:** Academic Software Development

**Country:** India

## 14. Licence

An open-source licence has not yet been selected.

---

### SmartCampus Management System

*Simplifying Campus Administration through Digital Technology.*
