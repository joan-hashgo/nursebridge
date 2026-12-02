from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
import sqlite3
import os
from datetime import datetime
from functools import wraps
import csv
import io

app = Flask(__name__, template_folder=".")
app.secret_key = "nurse-bridge-secret-key-change-this-in-production-2025"

# Database path
DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nursebridge.db")

# Admin credentials (change these!)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "nursebridge2025"

# Exam settings
EXAM_DURATION_MINUTES = 30
TOTAL_QUESTIONS = 20

# ==================== QUESTIONS ====================
QUESTIONS = [
    {
        "id": 1,
        "text": "Which of the following bones forms the medial wall of the orbit?",
        "options": ["Zygomatic", "Maxilla", "Ethmoid", "Sphenoid"],
        "answer": 2
    },
    {
        "id": 2,
        "text": "The foramen magnum is located in which bone?",
        "options": ["Occipital", "Temporal", "Sphenoid", "Frontal"],
        "answer": 0
    },
    {
        "id": 3,
        "text": "Which muscle is the primary flexor of the forearm at the elbow joint?",
        "options": ["Brachioradialis", "Biceps brachii", "Triceps brachii", "Anconeus"],
        "answer": 1
    },
    {
        "id": 4,
        "text": "The median nerve passes through which structure in the wrist?",
        "options": ["Cubital fossa", "Carpal tunnel", "Anatomical snuff box", "Guyon’s canal"],
        "answer": 1
    },
    {
        "id": 5,
        "text": "Which cranial nerve is responsible for the majority of parasympathetic innervation to the thoracic and abdominal viscera?",
        "options": ["Facial (VII)", "Glossopharyngeal (IX)", "Vagus (X)", "Hypoglossal (XII)"],
        "answer": 2
    },
    {
        "id": 6,
        "text": "The circle of Willis is formed by branches of which two arteries?",
        "options": ["Internal carotid and vertebral", "External carotid and basilar", "Subclavian and common carotid", "Middle cerebral and posterior cerebral"],
        "answer": 0
    },
    {
        "id": 7,
        "text": "Which structure separates the right and left pleural cavities?",
        "options": ["Diaphragm", "Mediastinum", "Pericardium", "Costal pleura"],
        "answer": 1
    },
    {
        "id": 8,
        "text": "The right lung has how many lobes?",
        "options": ["2", "3", "4", "5"],
        "answer": 1
    },
    {
        "id": 9,
        "text": "Which of the following is a branch of the abdominal aorta?",
        "options": ["Right common carotid", "Inferior mesenteric artery", "Axillary artery", "Internal thoracic artery"],
        "answer": 1
    },
    {
        "id": 10,
        "text": "The portal vein is formed by the union of which two veins?",
        "options": ["Superior mesenteric and splenic", "Inferior mesenteric and hepatic", "Renal and gonadal", "Azygos and hemiazygos"],
        "answer": 0
    },
    {
        "id": 11,
        "text": "Which part of the small intestine is the longest?",
        "options": ["Duodenum", "Jejunum", "Ileum", "Cecum"],
        "answer": 2
    },
    {
        "id": 12,
        "text": "The greater omentum is attached to which part of the stomach?",
        "options": ["Lesser curvature", "Greater curvature", "Fundus only", "Pylorus only"],
        "answer": 1
    },
    {
        "id": 13,
        "text": "Which structure is found in the inguinal canal in females?",
        "options": ["Spermatic cord", "Round ligament of the uterus", "Uterine tube", "Ovarian ligament"],
        "answer": 1
    },
    {
        "id": 14,
        "text": "The femoral artery becomes the popliteal artery after passing through which structure?",
        "options": ["Adductor hiatus", "Femoral triangle", "Popliteal fossa", "Hunter’s canal (only)"],
        "answer": 0
    },
    {
        "id": 15,
        "text": "Which muscle forms the floor of the femoral triangle?",
        "options": ["Sartorius", "Adductor longus", "Iliopsoas and pectineus", "Rectus femoris"],
        "answer": 2
    },
    {
        "id": 16,
        "text": "The sciatic nerve divides into which two nerves?",
        "options": ["Femoral and obturator", "Tibial and common peroneal (fibular)", "Sural and saphenous", "Deep and superficial peroneal"],
        "answer": 1
    },
    {
        "id": 17,
        "text": "Which of the following is a content of the anatomical snuff box?",
        "options": ["Radial artery", "Ulnar artery", "Median nerve", "Basilic vein"],
        "answer": 0
    },
    {
        "id": 18,
        "text": "The pituitary gland lies in which structure?",
        "options": ["Anterior cranial fossa", "Sella turcica", "Posterior cranial fossa", "Middle ear cavity"],
        "answer": 1
    },
    {
        "id": 19,
        "text": "Which vertebra has a dens (odontoid process)?",
        "options": ["Atlas (C1)", "Axis (C2)", "C7", "T1"],
        "answer": 1
    },
    {
        "id": 20,
        "text": "The left recurrent laryngeal nerve loops around which structure?",
        "options": ["Right subclavian artery", "Arch of the aorta", "Left common carotid artery", "Pulmonary trunk"],
        "answer": 1
    }
]


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            matric TEXT NOT NULL,
            level TEXT,
            answers TEXT NOT NULL,
            score INTEGER NOT NULL,
            percentage INTEGER NOT NULL,
            started_at TEXT,
            submitted_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/exam", methods=["GET", "POST"])
def exam_entry():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        matric = request.form.get("matric", "").strip()
        level = request.form.get("level", "Year 1")

        if not name or not matric:
            flash("Please enter both Full Name and Matric Number.", "error")
            return redirect(url_for("exam_entry"))

        session["student_name"] = name
        session["student_matric"] = matric
        session["student_level"] = level
        session["started_at"] = datetime.now().isoformat()
        session["answers"] = {}

        return redirect(url_for("take_exam"))

    return render_template("exam_entry.html")


@app.route("/take-exam")
def take_exam():
    if "student_name" not in session:
        return redirect(url_for("exam_entry"))

    return render_template(
        "exam.html",
        questions=QUESTIONS,
        student_name=session.get("student_name"),
        student_matric=session.get("student_matric"),
        duration=EXAM_DURATION_MINUTES
    )


@app.route("/submit-exam", methods=["POST"])
def submit_exam():
    if "student_name" not in session:
        return redirect(url_for("index"))

    answers = {}
    for i in range(1, TOTAL_QUESTIONS + 1):
        ans = request.form.get(f"q{i}")
        if ans is not None:
            answers[str(i)] = int(ans)

    # Calculate score
    score = 0
    for q in QUESTIONS:
        qid = str(q["id"])
        if qid in answers and answers[qid] == q["answer"]:
            score += 1

    percentage = round((score / TOTAL_QUESTIONS) * 100)

    # Save to database
    conn = get_db()
    conn.execute(
        """INSERT INTO submissions 
           (name, matric, level, answers, score, percentage, started_at, submitted_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session.get("student_name"),
            session.get("student_matric"),
            session.get("student_level"),
            str(answers),
            score,
            percentage,
            session.get("started_at"),
            datetime.now().isoformat()
        )
    )
    conn.commit()
    conn.close()

    # Clear student session
    name = session.get("student_name")
    session.pop("student_name", None)
    session.pop("student_matric", None)
    session.pop("student_level", None)
    session.pop("started_at", None)
    session.pop("answers", None)

    return render_template("confirmation.html", name=name)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin_dashboard"))
        else:
            flash("Incorrect username or password.", "error")

    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("index"))


@app.route("/admin")
@login_required
def admin_dashboard():
    conn = get_db()
    submissions = conn.execute(
        "SELECT * FROM submissions ORDER BY submitted_at DESC"
    ).fetchall()
    conn.close()

    return render_template("admin_dashboard.html", submissions=submissions)


@app.route("/admin/view/<int:sub_id>")
@login_required
def admin_view(sub_id):
    conn = get_db()
    sub = conn.execute("SELECT * FROM submissions WHERE id = ?", (sub_id,)).fetchone()
    conn.close()

    if not sub:
        flash("Submission not found.", "error")
        return redirect(url_for("admin_dashboard"))

    # Parse answers
    import ast
    try:
        answers = ast.literal_eval(sub["answers"])
    except:
        answers = {}

    return render_template(
        "admin_view.html",
        sub=sub,
        questions=QUESTIONS,
        answers=answers
    )


@app.route("/admin/export")
@login_required
def admin_export():
    conn = get_db()
    submissions = conn.execute(
        "SELECT name, matric, level, score, percentage, submitted_at FROM submissions ORDER BY submitted_at DESC"
    ).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Matric", "Level", "Score", "Percentage", "Submitted At"])

    for s in submissions:
        writer.writerow([s["name"], s["matric"], s["level"], s["score"], s["percentage"], s["submitted_at"]])

    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode("utf-8")),
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"NurseBridge_Results_{datetime.now().strftime('%Y%m%d')}.csv"
    )


@app.route("/admin/delete/<int:sub_id>", methods=["POST"])
@login_required
def admin_delete(sub_id):
    conn = get_db()
    conn.execute("DELETE FROM submissions WHERE id = ?", (sub_id,))
    conn.commit()
    conn.close()
    flash("Submission deleted.", "success")
    return redirect(url_for("admin_dashboard"))


# Initialize database on startup
init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
