from flask import Flask, render_template, request, redirect, url_for, session, flash, g
import sqlite3
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "kajer_bua.db")


# =========================================================
# Database helper functions
# =========================================================
def get_db():
    """Open database connection only once for each request."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def column_exists(table_name, column_name):
    """Small migration helper for beginner-friendly SQLite updates."""
    db = get_db()
    columns = db.execute(f"PRAGMA table_info({table_name})").fetchall()
    return any(column["name"] == column_name for column in columns)


def create_notification(user_id, title, message, booking_id=None):
    """Create a notification for customer, worker or admin user."""
    if not user_id:
        return

    db = get_db()
    db.execute(
        """
        INSERT INTO notifications (user_id, booking_id, title, message)
        VALUES (?, ?, ?, ?)
        """,
        (user_id, booking_id, title, message),
    )


def init_db():
    """Create all tables and add missing columns if the project is updated later."""
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'customer',
            address TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS workers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT NOT NULL,
            age INTEGER,
            phone TEXT,
            location TEXT NOT NULL,
            category TEXT NOT NULL,
            experience TEXT,
            hourly_rate INTEGER,
            monthly_rate INTEGER,
            availability TEXT,
            skills TEXT,
            bio TEXT,
            image TEXT,
            rating REAL DEFAULT 4.5,
            status TEXT DEFAULT 'active',
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # If someone already ran the old version, this adds user_id without deleting data.
    if not column_exists("workers", "user_id"):
        db.execute("ALTER TABLE workers ADD COLUMN user_id INTEGER")

    db.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            worker_id INTEGER NOT NULL,
            service_type TEXT NOT NULL,
            booking_date TEXT NOT NULL,
            booking_time TEXT NOT NULL,
            address TEXT NOT NULL,
            note TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(worker_id) REFERENCES workers(id)
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            worker_id INTEGER NOT NULL,
            rating INTEGER NOT NULL,
            comment TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(worker_id) REFERENCES workers(id)
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            booking_id INTEGER,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(booking_id) REFERENCES bookings(id)
        )
    """)

    # Create default admin if not exists
    admin = db.execute("SELECT id FROM users WHERE email = ?", ("admin@kajerbua.com",)).fetchone()
    if admin is None:
        db.execute(
            "INSERT INTO users (name, email, phone, password, role, address) VALUES (?, ?, ?, ?, ?, ?)",
            (
                "Admin User",
                "admin@kajerbua.com",
                "01700000000",
                generate_password_hash("admin123"),
                "admin",
                "Dhaka, Bangladesh",
            ),
        )

    # Add sample workers only once. These are admin-created demo workers.
    count = db.execute("SELECT COUNT(*) AS total FROM workers").fetchone()["total"]
    if count == 0:
        sample_workers = [
            (
                None, "Amena Begum", 38, "01711111111", "Dhaka", "Full-time Homemaker", "8 years",
                250, 18000, "Available Now", "Cooking, Cleaning, Child Care",
                "Experienced homemaker skilled in daily cooking, deep cleaning and child support for busy families.",
                "", 4.8, "active"
            ),
            (
                None, "Rina Akter", 32, "01722222222", "Uttara", "Part-time Cleaning", "5 years",
                200, 12000, "Morning Shift", "Cleaning, Laundry, Dishwashing",
                "Reliable part-time support for apartment cleaning, laundry and kitchen maintenance.",
                "", 4.7, "active"
            ),
            (
                None, "Moyna Khatun", 42, "01733333333", "Gulshan", "Cooking Specialist", "10 years",
                300, 22000, "Evening Shift", "Bangla Food, Healthy Meals, Guest Cooking",
                "Professional cook for family meals, office lunch preparation and special guest arrangements.",
                "", 4.9, "active"
            ),
            (
                None, "Salma Begum", 29, "01744444444", "Mirpur", "Child Care", "6 years",
                280, 20000, "Available Now", "Baby Care, School Pickup, Light Cleaning",
                "Caring and patient child-care helper with experience supporting newborns and school-going children.",
                "", 4.6, "active"
            ),
            (
                None, "Hasina Banu", 45, "01755555555", "Dhanmondi", "Elder Care", "12 years",
                350, 26000, "Full Day", "Elder Support, Medicine Reminder, Cooking",
                "Trusted elder-care assistant for families needing gentle support and daily home assistance.",
                "", 4.8, "active"
            ),
            (
                None, "Shila Akter", 27, "01766666666", "Banani", "Deep Cleaning", "4 years",
                220, 14000, "Weekend", "Bathroom Cleaning, Floor Cleaning, Kitchen Cleaning",
                "Fast and organized cleaner for deep cleaning, moving-in cleaning and weekly maintenance.",
                "", 4.5, "active"
            ),
        ]
        db.executemany("""
            INSERT INTO workers
            (user_id, name, age, phone, location, category, experience, hourly_rate, monthly_rate,
             availability, skills, bio, image, rating, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_workers)

    db.commit()


@app.before_request
def before_request():
    init_db()


@app.context_processor
def inject_notification_count():
    """Show unread notification count in navbar for logged-in users."""
    unread_notification_count = 0
    if session.get("user_id"):
        db = get_db()
        unread_notification_count = db.execute(
            "SELECT COUNT(*) AS total FROM notifications WHERE user_id = ? AND is_read = 0",
            (session["user_id"],),
        ).fetchone()["total"]
    return {"unread_notification_count": unread_notification_count}


# =========================================================
# Decorators
# =========================================================
def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("index"))
        return view(*args, **kwargs)
    return wrapped_view


def customer_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("role") != "customer":
            flash("Customer account required for this action.", "danger")
            return redirect(url_for("index"))
        return view(*args, **kwargs)
    return wrapped_view


def worker_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("role") != "worker":
            flash("Worker account required.", "danger")
            return redirect(url_for("index"))
        return view(*args, **kwargs)
    return wrapped_view


# =========================================================
# Public routes
# =========================================================
@app.route("/")
def index():
    db = get_db()
    featured_workers = db.execute(
        "SELECT * FROM workers WHERE status = 'active' ORDER BY rating DESC LIMIT 3"
    ).fetchall()
    total_workers = db.execute("SELECT COUNT(*) AS total FROM workers WHERE status='active'").fetchone()["total"]
    total_bookings = db.execute("SELECT COUNT(*) AS total FROM bookings").fetchone()["total"]
    return render_template(
        "index.html",
        featured_workers=featured_workers,
        total_workers=total_workers,
        total_bookings=total_bookings,
    )


@app.route("/search")
def search():
    db = get_db()
    keyword = request.args.get("keyword", "").strip()
    location = request.args.get("location", "").strip()
    category = request.args.get("category", "").strip()

    query = "SELECT * FROM workers WHERE status = 'active'"
    params = []

    if keyword:
        query += " AND (name LIKE ? OR skills LIKE ? OR bio LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])

    if location:
        query += " AND location LIKE ?"
        params.append(f"%{location}%")

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY rating DESC"
    workers = db.execute(query, params).fetchall()

    categories = db.execute("SELECT DISTINCT category FROM workers WHERE status='active' ORDER BY category").fetchall()
    locations = db.execute("SELECT DISTINCT location FROM workers WHERE status='active' ORDER BY location").fetchall()

    return render_template(
        "search.html",
        workers=workers,
        categories=categories,
        locations=locations,
        keyword=keyword,
        location=location,
        category=category,
    )


@app.route("/worker/<int:worker_id>")
def worker_detail(worker_id):
    db = get_db()
    worker = db.execute("SELECT * FROM workers WHERE id = ?", (worker_id,)).fetchone()
    if worker is None:
        flash("Worker not found.", "danger")
        return redirect(url_for("search"))

    reviews = db.execute("""
        SELECT reviews.*, users.name AS user_name
        FROM reviews
        JOIN users ON reviews.user_id = users.id
        WHERE reviews.worker_id = ?
        ORDER BY reviews.created_at DESC
    """, (worker_id,)).fetchall()

    return render_template("worker_detail.html", worker=worker, reviews=reviews)


# =========================================================
# Authentication routes
# =========================================================
@app.route("/register", methods=["GET", "POST"])
def register():
    """Customer registration."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Name, email and password are required.", "danger")
            return redirect(url_for("register"))

        db = get_db()
        old_user = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if old_user:
            flash("This email is already registered. Please login.", "warning")
            return redirect(url_for("login"))

        db.execute(
            "INSERT INTO users (name, email, phone, password, role, address) VALUES (?, ?, ?, ?, ?, ?)",
            (name, email, phone, generate_password_hash(password), "customer", address),
        )
        db.commit()
        flash("Customer account created successfully. Please login.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/worker/register", methods=["GET", "POST"])
def worker_register():
    """Kajer bua / homemaker self-registration."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        address = request.form.get("address", "").strip()

        age = request.form.get("age", 0)
        location = request.form.get("location", "").strip()
        category = request.form.get("category", "").strip()
        experience = request.form.get("experience", "").strip()
        hourly_rate = request.form.get("hourly_rate", 0)
        monthly_rate = request.form.get("monthly_rate", 0)
        availability = request.form.get("availability", "").strip()
        skills = request.form.get("skills", "").strip()
        bio = request.form.get("bio", "").strip()

        if not name or not email or not phone or not password or not location or not category:
            flash("Name, email, phone, password, location and service category are required.", "danger")
            return redirect(url_for("worker_register"))

        db = get_db()
        old_user = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if old_user:
            flash("This email is already registered. Please login.", "warning")
            return redirect(url_for("login"))

        user_cursor = db.execute(
            "INSERT INTO users (name, email, phone, password, role, address) VALUES (?, ?, ?, ?, ?, ?)",
            (name, email, phone, generate_password_hash(password), "worker", address),
        )
        user_id = user_cursor.lastrowid

        db.execute("""
            INSERT INTO workers
            (user_id, name, age, phone, location, category, experience, hourly_rate, monthly_rate,
             availability, skills, bio, image, rating, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, name, age, phone, location, category, experience, hourly_rate, monthly_rate,
            availability, skills, bio, "", 4.5, "active"
        ))

        db.commit()
        flash("Worker account created successfully. Please login to manage your profile.", "success")
        return redirect(url_for("login"))

    return render_template("worker_register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['name']}!", "success")

            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            if user["role"] == "worker":
                return redirect(url_for("worker_dashboard"))
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out successfully.", "info")
    return redirect(url_for("index"))


# =========================================================
# Customer routes
# =========================================================
@app.route("/book/<int:worker_id>", methods=["POST"])
@login_required
@customer_required
def book_worker(worker_id):
    service_type = request.form.get("service_type", "").strip()
    booking_date = request.form.get("booking_date", "").strip()
    booking_time = request.form.get("booking_time", "").strip()
    address = request.form.get("address", "").strip()
    note = request.form.get("note", "").strip()

    if not service_type or not booking_date or not booking_time or not address:
        flash("Please fill all required booking fields.", "danger")
        return redirect(url_for("worker_detail", worker_id=worker_id))

    db = get_db()
    worker = db.execute(
        "SELECT id, user_id, name FROM workers WHERE id = ? AND status='active'",
        (worker_id,),
    ).fetchone()
    if worker is None:
        flash("This worker is not available for booking.", "danger")
        return redirect(url_for("search"))

    booking_cursor = db.execute("""
        INSERT INTO bookings
        (user_id, worker_id, service_type, booking_date, booking_time, address, note)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (session["user_id"], worker_id, service_type, booking_date, booking_time, address, note))

    booking_id = booking_cursor.lastrowid

    # This is the main requested feature:
    # if this worker has a login account, send notification to the worker dashboard.
    create_notification(
        worker["user_id"],
        "New hire request received",
        f"{session.get('name')} wants to hire you for {service_type} on {booking_date} at {booking_time}.",
        booking_id,
    )

    db.commit()
    flash("Booking request submitted successfully. Worker/Admin can now see this request.", "success")
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
@login_required
def dashboard():
    if session.get("role") == "worker":
        return redirect(url_for("worker_dashboard"))
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    bookings = db.execute("""
        SELECT bookings.*, workers.name AS worker_name, workers.location, workers.category, workers.phone AS worker_phone
        FROM bookings
        JOIN workers ON bookings.worker_id = workers.id
        WHERE bookings.user_id = ?
        ORDER BY bookings.created_at DESC
    """, (session["user_id"],)).fetchall()

    notifications = db.execute("""
        SELECT * FROM notifications
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 8
    """, (session["user_id"],)).fetchall()

    return render_template("dashboard.html", user=user, bookings=bookings, notifications=notifications)


@app.route("/review/<int:worker_id>", methods=["POST"])
@login_required
@customer_required
def add_review(worker_id):
    rating = int(request.form.get("rating", 5))
    comment = request.form.get("comment", "").strip()

    db = get_db()
    db.execute(
        "INSERT INTO reviews (user_id, worker_id, rating, comment) VALUES (?, ?, ?, ?)",
        (session["user_id"], worker_id, rating, comment),
    )

    average = db.execute("SELECT AVG(rating) AS avg_rating FROM reviews WHERE worker_id = ?", (worker_id,)).fetchone()["avg_rating"]
    if average:
        db.execute("UPDATE workers SET rating = ? WHERE id = ?", (round(average, 1), worker_id))
    db.commit()

    flash("Review added successfully.", "success")
    return redirect(url_for("worker_detail", worker_id=worker_id))


# =========================================================
# Worker routes
# =========================================================
@app.route("/worker/dashboard")
@login_required
@worker_required
def worker_dashboard():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    worker = db.execute("SELECT * FROM workers WHERE user_id = ?", (session["user_id"],)).fetchone()

    if worker is None:
        flash("Worker profile not found. Please contact admin.", "danger")
        return redirect(url_for("index"))

    bookings = db.execute("""
        SELECT bookings.*, users.name AS customer_name, users.phone AS customer_phone, users.email AS customer_email
        FROM bookings
        JOIN users ON bookings.user_id = users.id
        WHERE bookings.worker_id = ?
        ORDER BY bookings.created_at DESC
    """, (worker["id"],)).fetchall()

    notifications = db.execute("""
        SELECT * FROM notifications
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 10
    """, (session["user_id"],)).fetchall()

    total_requests = len(bookings)
    pending_requests = sum(1 for booking in bookings if booking["status"] == "Pending")
    approved_requests = sum(1 for booking in bookings if booking["status"] == "Approved")
    completed_jobs = sum(1 for booking in bookings if booking["status"] == "Completed")

    return render_template(
        "worker_dashboard.html",
        user=user,
        worker=worker,
        bookings=bookings,
        notifications=notifications,
        total_requests=total_requests,
        pending_requests=pending_requests,
        approved_requests=approved_requests,
        completed_jobs=completed_jobs,
    )


@app.route("/worker/profile/edit", methods=["GET", "POST"])
@login_required
@worker_required
def worker_profile_edit():
    db = get_db()
    worker = db.execute("SELECT * FROM workers WHERE user_id = ?", (session["user_id"],)).fetchone()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()

    if worker is None:
        flash("Worker profile not found.", "danger")
        return redirect(url_for("worker_dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        age = request.form.get("age", 0)
        location = request.form.get("location", "").strip()
        category = request.form.get("category", "").strip()
        experience = request.form.get("experience", "").strip()
        hourly_rate = request.form.get("hourly_rate", 0)
        monthly_rate = request.form.get("monthly_rate", 0)
        availability = request.form.get("availability", "").strip()
        skills = request.form.get("skills", "").strip()
        bio = request.form.get("bio", "").strip()

        if not name or not phone or not location or not category:
            flash("Name, phone, location and category are required.", "danger")
            return redirect(url_for("worker_profile_edit"))

        db.execute(
            "UPDATE users SET name = ?, phone = ?, address = ? WHERE id = ?",
            (name, phone, address, session["user_id"]),
        )
        db.execute("""
            UPDATE workers
            SET name = ?, age = ?, phone = ?, location = ?, category = ?, experience = ?,
                hourly_rate = ?, monthly_rate = ?, availability = ?, skills = ?, bio = ?
            WHERE user_id = ?
        """, (
            name, age, phone, location, category, experience,
            hourly_rate, monthly_rate, availability, skills, bio, session["user_id"]
        ))
        db.commit()

        session["name"] = name
        flash("Your worker profile updated successfully.", "success")
        return redirect(url_for("worker_dashboard"))

    return render_template("worker_edit_profile.html", worker=worker, user=user)


@app.route("/notifications/read", methods=["POST"])
@login_required
def mark_notifications_read():
    db = get_db()
    db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (session["user_id"],))
    db.commit()
    flash("Notifications marked as read.", "success")

    if session.get("role") == "worker":
        return redirect(url_for("worker_dashboard"))
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("dashboard"))


# =========================================================
# Admin routes
# =========================================================
@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():
    db = get_db()
    total_users = db.execute("SELECT COUNT(*) AS total FROM users WHERE role='customer'").fetchone()["total"]
    total_workers = db.execute("SELECT COUNT(*) AS total FROM workers WHERE status='active'").fetchone()["total"]
    pending_bookings = db.execute("SELECT COUNT(*) AS total FROM bookings WHERE status='Pending'").fetchone()["total"]
    completed_bookings = db.execute("SELECT COUNT(*) AS total FROM bookings WHERE status='Completed'").fetchone()["total"]

    latest_bookings = db.execute("""
        SELECT bookings.*, users.name AS customer_name, workers.name AS worker_name
        FROM bookings
        JOIN users ON bookings.user_id = users.id
        JOIN workers ON bookings.worker_id = workers.id
        ORDER BY bookings.created_at DESC
        LIMIT 6
    """).fetchall()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_workers=total_workers,
        pending_bookings=pending_bookings,
        completed_bookings=completed_bookings,
        latest_bookings=latest_bookings,
    )


@app.route("/admin/workers", methods=["GET", "POST"])
@login_required
@admin_required
def admin_workers():
    db = get_db()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        age = request.form.get("age", 0)
        phone = request.form.get("phone", "").strip()
        location = request.form.get("location", "").strip()
        category = request.form.get("category", "").strip()
        experience = request.form.get("experience", "").strip()
        hourly_rate = request.form.get("hourly_rate", 0)
        monthly_rate = request.form.get("monthly_rate", 0)
        availability = request.form.get("availability", "").strip()
        skills = request.form.get("skills", "").strip()
        bio = request.form.get("bio", "").strip()

        if not name or not location or not category:
            flash("Worker name, location and category are required.", "danger")
            return redirect(url_for("admin_workers"))

        db.execute("""
            INSERT INTO workers
            (user_id, name, age, phone, location, category, experience, hourly_rate, monthly_rate, availability, skills, bio)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (None, name, age, phone, location, category, experience, hourly_rate, monthly_rate, availability, skills, bio))
        db.commit()
        flash("New worker added successfully.", "success")
        return redirect(url_for("admin_workers"))

    workers = db.execute("""
        SELECT workers.*, users.email AS login_email
        FROM workers
        LEFT JOIN users ON workers.user_id = users.id
        ORDER BY workers.id DESC
    """).fetchall()
    return render_template("admin_workers.html", workers=workers)


@app.route("/admin/workers/<int:worker_id>/toggle")
@login_required
@admin_required
def toggle_worker(worker_id):
    db = get_db()
    worker = db.execute("SELECT status FROM workers WHERE id = ?", (worker_id,)).fetchone()
    if worker:
        new_status = "inactive" if worker["status"] == "active" else "active"
        db.execute("UPDATE workers SET status = ? WHERE id = ?", (new_status, worker_id))
        db.commit()
        flash("Worker status updated.", "success")
    return redirect(url_for("admin_workers"))


@app.route("/admin/bookings")
@login_required
@admin_required
def admin_bookings():
    db = get_db()
    bookings = db.execute("""
        SELECT bookings.*, users.name AS customer_name, users.phone AS customer_phone,
               workers.name AS worker_name, workers.user_id AS worker_user_id
        FROM bookings
        JOIN users ON bookings.user_id = users.id
        JOIN workers ON bookings.worker_id = workers.id
        ORDER BY bookings.created_at DESC
    """).fetchall()
    return render_template("admin_bookings.html", bookings=bookings)


@app.route("/admin/bookings/<int:booking_id>/status", methods=["POST"])
@login_required
@admin_required
def update_booking_status(booking_id):
    status = request.form.get("status", "Pending")
    db = get_db()

    booking = db.execute("""
        SELECT bookings.*, users.name AS customer_name, workers.name AS worker_name, workers.user_id AS worker_user_id
        FROM bookings
        JOIN users ON bookings.user_id = users.id
        JOIN workers ON bookings.worker_id = workers.id
        WHERE bookings.id = ?
    """, (booking_id,)).fetchone()

    if booking is None:
        flash("Booking not found.", "danger")
        return redirect(url_for("admin_bookings"))

    db.execute("UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id))

    # Notify customer about admin decision.
    create_notification(
        booking["user_id"],
        "Booking status updated",
        f"Your booking with {booking['worker_name']} is now {status}.",
        booking_id,
    )

    # Notify worker too, if worker has self-registered account.
    create_notification(
        booking["worker_user_id"],
        "Booking status updated",
        f"Your booking request from {booking['customer_name']} is now {status}.",
        booking_id,
    )

    db.commit()
    flash("Booking status updated successfully.", "success")
    return redirect(url_for("admin_bookings"))


if __name__ == "__main__":
    app.run(debug=True)
