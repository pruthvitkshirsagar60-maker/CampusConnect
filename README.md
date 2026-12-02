# CampusConnect — College Event Registration Website

A complete Python Flask + SQLite mini-project for Unit V: Web Development with Python.

## Features
- Responsive public website with event cards and search
- Event details and student registration form
- Unique registration confirmation / entry pass
- SQLite database for events, admins and registrations
- Admin login and dashboard with counts
- Add/delete events and remove registrations
- Duplicate registration protection and seat-capacity check
- Print-friendly confirmation pass

## Requirements
- Python 3.10+
- Internet connection only if you want the optional Google Fonts to load

## Run on Windows
1. Extract the ZIP.
2. Open the extracted `college_event_registration` folder.
3. Click the address bar in File Explorer, type `cmd`, and press Enter.
4. Run these commands:

```bat
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py app.py
```

5. Open `http://127.0.0.1:5000` in your browser.

## Admin login
- URL: `http://127.0.0.1:5000/admin/login`
- Email: `admin@college.edu`
- Password: `Admin@12345`

Change the default credentials before using this outside a local demo. You can set environment variables `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and `SECRET_KEY` before the first run. The default admin is created only when the database is first initialized.

## Database
The app creates `events.db` automatically on first run and seeds five sample events. Delete `events.db` if you want to reset the demo database and seed it again.

## Notes
- Sample dates and college identity are demo content; update them to match your college before submission.
- This is a classroom/demo project. Before public deployment, add CSRF protection, stronger admin account management, HTTPS, and production server configuration.
