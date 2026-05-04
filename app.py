from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3, os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "placement_secret_2024"
DB = os.path.join(os.path.dirname(__file__), "placement.db")

USERS = {
    "student": {"password": "student123", "role": "student", "name": "Rahul Sharma"},
    "admin":   {"password": "admin123",   "role": "admin",   "name": "Dr. Arun Mehta"},
}

def get_db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = get_db(); c = con.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT, role TEXT, package TEXT, location TEXT,
        deadline TEXT, description TEXT, status TEXT DEFAULT 'Open')""")
    c.execute("""CREATE TABLE IF NOT EXISTS interviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT, round TEXT, date TEXT, time TEXT, venue TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE, name TEXT, branch TEXT,
        cgpa REAL, resume_status TEXT DEFAULT 'Not Uploaded',
        placed_status TEXT DEFAULT 'Not Placed')""")
    c.execute("""CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT, job_id INTEGER, company TEXT, role TEXT,
        applied_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        target TEXT,
        icon TEXT, title TEXT, message TEXT,
        link TEXT DEFAULT '',
        is_read INTEGER DEFAULT 0,
        created_at TEXT)""")

    if c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0:
        jobs = [
            ("Google","SWE Intern","2 LPA","Bangalore","2026-05-20","Python, DSA, System Design"),
            ("Microsoft","Full Stack Dev","45 LPA","Hyderabad","2026-05-25","React, Node.js, Azure"),
            ("Amazon","SDE-1","42 LPA","Bangalore","2026-06-01","Java, LLD, AWS"),
            ("Infosys","Systems Engineer","3.6 LPA","Pune","2026-05-15","Aptitude, Communication"),
            ("Wipro","Project Engineer","3.5 LPA","Chennai","2026-05-18","C++, DBMS"),
            ("Zoho","Software Dev","6 LPA","Chennai","2026-05-30","Problem Solving, C"),
            ("TCS","Ninja","3.36 LPA","Multiple","2026-05-10","Aptitude, Coding"),
            ("PhonePe","Backend Eng","35 LPA","Bangalore","2026-06-05","Golang, Microservices"),
        ]
        c.executemany("INSERT INTO jobs(company,role,package,location,deadline,description) VALUES(?,?,?,?,?,?)", jobs)
    if c.execute("SELECT COUNT(*) FROM interviews").fetchone()[0] == 0:
        ivs = [
            ("Google","Online Assessment","2026-05-05","10:00 AM","Virtual"),
            ("Microsoft","Technical Round 1","2026-05-08","11:00 AM","Virtual"),
            ("Amazon","Aptitude Test","2026-05-06","09:00 AM","Virtual"),
            ("Infosys","HR Round","2026-05-12","02:00 PM","Room 301"),
            ("Zoho","Coding Test","2026-05-14","10:00 AM","Lab 2"),
            ("TCS","TCS NQT","2026-05-10","09:30 AM","Exam Hall"),
        ]
        c.executemany("INSERT INTO interviews(company,round,date,time,venue) VALUES(?,?,?,?,?)", ivs)
    if c.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        c.executemany("INSERT INTO students(username,name,branch,cgpa,resume_status,placed_status) VALUES(?,?,?,?,?,?)", [
            ("student","Rahul Sharma","CSE",8.7,"Uploaded","Not Placed"),
            ("alice","Alice Johnson","ECE",8.2,"Uploaded","Placed - Google"),
            ("bob","Bob Kumar","IT",7.9,"Not Uploaded","Not Placed"),
        ])
    # Seed some initial notifications
    if c.execute("SELECT COUNT(*) FROM notifications").fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        seed = [
            ("all","📢","New Drive Announced","Amazon SDE-1 drive announced with 42 LPA package","/jobs",0,now),
            ("all","📅","Schedule Update","Google Online Assessment scheduled for May 5, 10:00 AM","/schedule",0,now),
            ("all","📋","Reminder","Resume submission deadline extended to May 10","",0,now),
        ]
        c.executemany("INSERT INTO notifications(target,icon,title,message,link,is_read,created_at) VALUES(?,?,?,?,?,?,?)", seed)
    con.commit(); con.close()

def add_notification(target, icon, title, message, link=""):
    """Add a notification. target = 'all', a username, or 'admin'."""
    con = get_db()
    con.execute(
        "INSERT INTO notifications(target,icon,title,message,link,created_at) VALUES(?,?,?,?,?,?)",
        (target, icon, title, message, link, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    con.commit(); con.close()

def relative_time(dt_str):
    """Convert '2026-05-04 14:30:00' to '2m ago', '1h ago', etc."""
    try:
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
    except:
        return dt_str
    diff = datetime.now() - dt
    secs = int(diff.total_seconds())
    if secs < 0:   return "just now"
    if secs < 60:  return "just now"
    if secs < 3600:
        m = secs // 60
        return str(m) + "m ago"
    if secs < 86400:
        h = secs // 3600
        return str(h) + "h ago"
    d = secs // 86400
    if d == 1: return "Yesterday"
    if d < 7:  return str(d) + "d ago"
    return dt.strftime("%b %d")

# ── Routes ─────────────────────────────────────────────────

@app.route("/")
def index(): return redirect(url_for("login"))

@app.route("/login", methods=["GET","POST"])
def login():
    error = ""
    if request.method == "POST":
        u = request.form.get("username","").strip()
        p = request.form.get("password","").strip()
        if u in USERS and USERS[u]["password"] == p:
            session["user"] = u
            session["role"] = USERS[u]["role"]
            session["name"] = USERS[u]["name"]
            return redirect(url_for("dashboard"))
        error = "Invalid credentials. Use  student / student123  or  admin / admin123"
    return render_template("login.html", error=error)

@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    if "user" not in session: return redirect(url_for("login"))
    con = get_db()
    student    = con.execute("SELECT * FROM students WHERE username=?", (session["user"],)).fetchone()
    job_count  = con.execute("SELECT COUNT(*) FROM jobs WHERE status='Open'").fetchone()[0]
    iv_count   = con.execute("SELECT COUNT(*) FROM interviews").fetchone()[0]
    placed     = con.execute("SELECT COUNT(*) FROM students WHERE placed_status != 'Not Placed'").fetchone()[0]
    app_count  = con.execute("SELECT COUNT(*) FROM applications WHERE username=?", (session["user"],)).fetchone()[0]
    con.close()
    return render_template("dashboard.html", student=student,
                           job_count=job_count, iv_count=iv_count,
                           placed=placed, app_count=app_count)

@app.route("/jobs")
def jobs():
    if "user" not in session: return redirect(url_for("login"))
    con = get_db()
    all_jobs = con.execute("SELECT * FROM jobs ORDER BY deadline").fetchall()
    # Get list of job IDs already applied by this user
    applied_rows = con.execute("SELECT job_id FROM applications WHERE username=?", (session["user"],)).fetchall()
    applied_ids = [r["job_id"] for r in applied_rows]
    con.close()
    return render_template("jobs.html", jobs=all_jobs, applied_ids=applied_ids)

@app.route("/schedule")
def schedule():
    if "user" not in session: return redirect(url_for("login"))
    con = get_db()
    ivs = con.execute("SELECT * FROM interviews ORDER BY date, time").fetchall()
    con.close()
    return render_template("schedule.html", interviews=ivs)

# ── API Endpoints ──────────────────────────────────────────

@app.route("/api/apply/<int:job_id>", methods=["POST"])
def apply(job_id):
    if "user" not in session:
        return jsonify({"error": "not logged in"}), 401

    con = get_db()
    # Check if already applied
    existing = con.execute("SELECT id FROM applications WHERE username=? AND job_id=?",
                           (session["user"], job_id)).fetchone()
    if existing:
        con.close()
        return jsonify({"error": "You have already applied to this drive."}), 400

    # Get job details
    job = con.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not job:
        con.close()
        return jsonify({"error": "Job not found"}), 404

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Save application
    con.execute("INSERT INTO applications(username,job_id,company,role,applied_at) VALUES(?,?,?,?,?)",
                (session["user"], job_id, job["company"], job["role"], now))

    # Notification for the student who applied
    con.execute(
        "INSERT INTO notifications(target,icon,title,message,link,created_at) VALUES(?,?,?,?,?,?)",
        (session["user"], "&#9989;", "Application Sent",
         "You applied to " + job["company"] + " - " + job["role"] + ". Good luck!",
         "/jobs", now)
    )

    # Notification for admin
    student = con.execute("SELECT name FROM students WHERE username=?", (session["user"],)).fetchone()
    student_name = student["name"] if student else session["user"]
    con.execute(
        "INSERT INTO notifications(target,icon,title,message,link,created_at) VALUES(?,?,?,?,?,?)",
        ("admin", "&#128220;", "New Application",
         student_name + " applied to " + job["company"] + " - " + job["role"],
         "/jobs", now)
    )

    con.commit(); con.close()

    return jsonify({
        "message": "Applied to " + job["company"] + " - " + job["role"] + " successfully!",
        "company": job["company"],
        "role": job["role"]
    })

@app.route("/api/notifications")
def get_notifications():
    """Return notifications for current user as JSON."""
    if "user" not in session:
        return jsonify([])

    con = get_db()
    # Get notifications targeted at: this user, 'all', or their role
    rows = con.execute("""
        SELECT * FROM notifications
        WHERE target=? OR target='all' OR target=?
        ORDER BY created_at DESC
        LIMIT 20
    """, (session["user"], session["role"])).fetchall()
    con.close()

    result = []
    for r in rows:
        result.append({
            "id": r["id"],
            "icon": r["icon"],
            "title": r["title"],
            "message": r["message"],
            "link": r["link"],
            "is_read": r["is_read"],
            "time": relative_time(r["created_at"]),
            "created_at": r["created_at"]
        })
    return jsonify(result)

@app.route("/api/notifications/read", methods=["POST"])
def mark_notifications_read():
    """Mark all notifications as read for current user."""
    if "user" not in session:
        return jsonify({"error": "not logged in"}), 401
    con = get_db()
    con.execute("UPDATE notifications SET is_read=1 WHERE target=? OR target='all' OR target=?",
                (session["user"], session["role"]))
    con.commit(); con.close()
    return jsonify({"message": "All marked as read"})

@app.route("/api/notifications/<int:nid>/read", methods=["POST"])
def mark_one_read(nid):
    if "user" not in session:
        return jsonify({"error": "not logged in"}), 401
    con = get_db()
    con.execute("UPDATE notifications SET is_read=1 WHERE id=?", (nid,))
    con.commit(); con.close()
    return jsonify({"message": "Marked as read"})

if __name__ == "__main__":
    init_db()
    print("\n  Placement Portal  ->  http://127.0.0.1:5000")
    print("  student/student123   |   admin/admin123\n")
    app.run(host="127.0.0.1", port=5000, debug=False)
