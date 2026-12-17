# EduLink — Educational Courses & 1-on-1 Tutoring Platform

**Course:** WEBC 4301 — Advanced Web Programming (Python 3 & Django)  
**Institution:** Faculty of Information Technology, Islamic University of Gaza

## Overview
EduLink is an integrated educational platform combining self-paced recorded courses (enrollment, lesson progress tracking, search/filter/pagination, session-based favorites) and live 1-on-1 tutoring sessions (tutor approval workflow, non-overlapping availability slots, booking state machine, reviews, and tutor dashboard).

## Tech Stack
- **Backend:** Python 3.11, Django 4.2, Django REST Framework (DRF)
- **Database:** MySQL (local via XAMPP) / SQLite (PythonAnywhere)
- **Frontend:** HTML5, Bootstrap 5, Bootstrap Icons, Custom CSS

## Local Setup
```bash
git clone <YOUR_GITHUB_REPO_URL>
cd edulink
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python seed_data.py
python manage.py runserver
```

## Demo Accounts
| Role | Username | Password | Notes |
| --- | --- | --- | --- |
| Admin | `admin` | *(created via createsuperuser)* | Access `/admin/` to approve tutors |
| Approved Tutor | `tutor1` | `Tutor12345!` | Has sample courses & future slots |
| Pending Tutor | `tutor_pending` | `Tutor12345!` | Hidden until approved (BR-1) |
| Student | `student1` | `Student12345!` | Can enroll, book, and review |

## REST API Endpoints
- `GET /api/courses/` — Public list of published courses from approved tutors.
- `GET /api/courses/<id>/` — Public course details including ordered lessons.
- `GET /api/bookings/` — Authenticated student's own bookings (`403` for non-students).
- `POST /api/bookings/` — Create a booking (`{"slot": 1, "note": "Need help"}`); enforces BR-1, BR-6, BR-9 with `400`/`403`/`404`.

## Database ERD
```mermaid
erDiagram
    User ||--|| Profile : has
    Category ||--o{ Course : contains
    User ||--o{ Course : teaches
    Course ||--o{ Lesson : includes
    User ||--o{ Enrollment : enrolls
    Course ||--o{ Enrollment : receives
    Enrollment }o--o{ Lesson : completes
    User ||--o{ AvailabilitySlot : offers
    AvailabilitySlot ||--o{ Booking : booked_in
    User ||--o{ Booking : books
    Booking ||--o| Review : rated_by
```