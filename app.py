import os
import sqlite3
import secrets
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "events.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

DEFAULT_EVENTS = [
    ("RoboRumble 2026", "Robotics", "Build, test and compete with your robot in a fun engineering challenge.", "2026-12-18", "09:30 AM", "Innovation Lab", 60),
    ("CodeSprint", "Technology", "A fast-paced coding challenge for creative problem solvers.", "2026-12-20", "10:00 AM", "Computer Lab 2", 80),
    ("Project Expo", "Exhibition", "Showcase student projects, prototypes and innovative ideas.", "2026-12-22", "11:00 AM", "Main Auditorium", 100),
    ("Cultural Pulse", "Cultural", "Celebrate music, dance, art and campus talent.", "2026-12-24", "04:00 PM", "Open Air Stage", 150),
    ("Tech Quiz", "Competition", "A team quiz covering science, engineering and technology.", "2026-12-26", "01:00 PM", "Seminar Hall", 50),
]

def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with connect_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            event_date TEXT NOT NULL,
            event_time TEXT NOT NULL,
            venue TEXT NOT NULL,
            capacity INTEGER NOT NULL DEFAULT 50,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            registration_code TEXT UNIQUE NOT NULL,
            event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            student_name TEXT NOT NULL,
            prn TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            department TEXT NOT NULL,
            year_of_study TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(event_id, email),
            UNIQUE(event_id, prn)
        );
        """)
        admin = db.execute("SELECT id FROM admins LIMIT 1").fetchone()
        if not admin:
            email = os.environ.get("ADMIN_EMAIL", "admin@college.edu")
            password = os.environ.get("ADMIN_PASSWORD", "Admin@12345")
            db.execute("INSERT INTO admins(email, password_hash) VALUES (?, ?)",
                       (email, generate_password_hash(password)))
        count = db.execute("SELECT COUNT(*) AS n FROM events").fetchone()["n"]
        if count == 0:
            for event in DEFAULT_EVENTS:
                db.execute("""INSERT INTO events
                    (title, category, description, event_date, event_time, venue, capacity, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (*event, datetime.now().isoformat(timespec="seconds")))
        db.commit()

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Please sign in to access the admin dashboard.", "warning")
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_year():
    return {"current_year": datetime.now().year}

@app.route("/")
def index():
    with connect_db() as db:
        events = db.execute("""
            SELECT e.*, (SELECT COUNT(*) FROM registrations r WHERE r.event_id=e.id) AS registered
            FROM events e ORDER BY e.event_date, e.event_time
        """).fetchall()
    return render_template("index.html", events=events)

@app.route("/events/<int:event_id>")
def event_detail(event_id):
    with connect_db() as db:
        event = db.execute("""
            SELECT e.*, (SELECT COUNT(*) FROM registrations r WHERE r.event_id=e.id) AS registered
            FROM events e WHERE e.id=?
        """, (event_id,)).fetchone()
    if not event:
        abort(404)
    return render_template("event_detail.html", event=event)

@app.route("/register/<int:event_id>", methods=["GET", "POST"])
def register(event_id):
    with connect_db() as db:
        event = db.execute("""
            SELECT e.*, (SELECT COUNT(*) FROM registrations r WHERE r.event_id=e.id) AS registered
            FROM events e WHERE e.id=?
        """, (event_id,)).fetchone()
    if not event:
        abort(404)
    if request.method == "POST":
        fields = ["student_name", "prn", "email", "phone", "department", "year_of_study"]
        data = {key: request.form.get(key, "").strip() for key in fields}
        if any(not value for value in data.values()):
            flash("Please complete every field.", "danger")
            return render_template("register.html", event=event, data=data)
        if len(data["student_name"]) < 2 or len(data["prn"]) < 3:
            flash("Please enter a valid name and PRN.", "danger")
            return render_template("register.html", event=event, data=data)
        if "@" not in data["email"] or "." not in data["email"].split("@")[-1]:
            flash("Please enter a valid email address.", "danger")
            return render_template("register.html", event=event, data=data)
        if not data["phone"].isdigit() or len(data["phone"]) != 10:
            flash("Enter a valid 10-digit mobile number.", "danger")
            return render_template("register.html", event=event, data=data)
        with connect_db() as db:
            count = db.execute("SELECT COUNT(*) AS n FROM registrations WHERE event_id=?", (event_id,)).fetchone()["n"]
            if count >= event["capacity"]:
                flash("Sorry, this event has reached its registration limit.", "danger")
                return redirect(url_for("event_detail", event_id=event_id))
            code = "CER-" + secrets.token_hex(4).upper()
            try:
                db.execute("""INSERT INTO registrations
                    (registration_code, event_id, student_name, prn, email, phone, department, year_of_study, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (code, event_id, data["student_name"], data["prn"], data["email"].lower(),
                     data["phone"], data["department"], data["year_of_study"],
                     datetime.now().isoformat(timespec="seconds")))
                db.commit()
            except sqlite3.IntegrityError:
                flash("This email or PRN is already registered for this event.", "warning")
                return render_template("register.html", event=event, data=data)
        return redirect(url_for("confirmation", code=code))
    return render_template("register.html", event=event, data={})

@app.route("/confirmation/<code>")
def confirmation(code):
    with connect_db() as db:
        registration = db.execute("""
            SELECT r.*, e.title, e.event_date, e.event_time, e.venue
            FROM registrations r JOIN events e ON e.id=r.event_id
            WHERE r.registration_code=?
        """, (code,)).fetchone()
    if not registration:
        abort(404)
    return render_template("confirmation.html", registration=registration)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with connect_db() as db:
            admin = db.execute("SELECT * FROM admins WHERE email=?", (email,)).fetchone()
        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_email"] = admin["email"]
            return redirect(url_for("admin_dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("index"))

@app.route("/admin")
@admin_required
def admin_dashboard():
    with connect_db() as db:
        stats = {
            "events": db.execute("SELECT COUNT(*) FROM events").fetchone()[0],
            "registrations": db.execute("SELECT COUNT(*) FROM registrations").fetchone()[0],
            "students": db.execute("SELECT COUNT(DISTINCT email) FROM registrations").fetchone()[0],
        }
        events = db.execute("""
            SELECT e.*, COUNT(r.id) AS registered
            FROM events e LEFT JOIN registrations r ON r.event_id=e.id
            GROUP BY e.id ORDER BY e.event_date
        """).fetchall()
        registrations = db.execute("""
            SELECT r.*, e.title AS event_title FROM registrations r
            JOIN events e ON e.id=r.event_id ORDER BY r.created_at DESC LIMIT 100
        """).fetchall()
    return render_template("admin_dashboard.html", stats=stats, events=events, registrations=registrations)

@app.route("/admin/events/add", methods=["POST"])
@admin_required
def add_event():
    values = [request.form.get(k, "").strip() for k in
              ["title", "category", "description", "event_date", "event_time", "venue", "capacity"]]
    try:
        capacity = int(values[6])
        if capacity < 1:
            raise ValueError
    except ValueError:
        flash("Capacity must be a positive whole number.", "danger")
        return redirect(url_for("admin_dashboard"))
    if not all(values[:6]):
        flash("Please complete all event fields.", "danger")
        return redirect(url_for("admin_dashboard"))
    with connect_db() as db:
        db.execute("""INSERT INTO events
            (title, category, description, event_date, event_time, venue, capacity, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (*values[:6], capacity, datetime.now().isoformat(timespec="seconds")))
        db.commit()
    flash("New event published successfully.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/events/<int:event_id>/delete", methods=["POST"])
@admin_required
def delete_event(event_id):
    with connect_db() as db:
        db.execute("DELETE FROM events WHERE id=?", (event_id,))
        db.commit()
    flash("Event and its registrations have been deleted.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/registrations/<int:registration_id>/delete", methods=["POST"])
@admin_required
def delete_registration(registration_id):
    with connect_db() as db:
        db.execute("DELETE FROM registrations WHERE id=?", (registration_id,))
        db.commit()
    flash("Registration removed.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/health")
def health():
    return {"status": "ok"}

init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
