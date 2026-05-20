"""
CommentShield AI — Flask Application Entry Point
Author: CommentShield Team
"""

import os
import csv
import json
import sqlite3
import io
import re
from datetime import datetime, timedelta
from functools import wraps
from flask import (
    Flask, render_template, request, jsonify, session,
    redirect, url_for, send_file, g
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

# Use absolute path so dotenv always loads correctly even after watchdog reloads
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(dotenv_path=os.path.join(_BASE_DIR, ".env"), override=True)

# ── App Setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "commentshield-dev-key-2024")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload limit
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["REPORTS_FOLDER"] = "reports"

for folder in [app.config["UPLOAD_FOLDER"], app.config["REPORTS_FOLDER"], "database"]:
    os.makedirs(folder, exist_ok=True)

# ── Database ──────────────────────────────────────────────────────────────────
DB_PATH = os.path.join("database", "comments.db")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    UNIQUE NOT NULL,
            email       TEXT    UNIQUE NOT NULL,
            password    TEXT    NOT NULL,
            created_at  TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS comments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER REFERENCES users(id),
            username    TEXT    NOT NULL,
            comment     TEXT    NOT NULL,
            label       TEXT    NOT NULL DEFAULT 'Safe',
            score       REAL    NOT NULL DEFAULT 0.0,
            severity    INTEGER NOT NULL DEFAULT 0,
            source      TEXT    DEFAULT 'manual',
            timestamp   TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS blacklist (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            username     TEXT    UNIQUE NOT NULL,
            toxic_count  INTEGER DEFAULT 0,
            avg_score    REAL    DEFAULT 0.0,
            risk_level   TEXT    DEFAULT 'Low',
            last_seen    TEXT    DEFAULT (datetime('now'))
        );
    """)
    db.commit()
    db.close()


init_db()

# ── Auth Helpers ──────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ── Routes: Pages ─────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    error = None
    if request.method == "POST":
        action = request.form.get("action", "login")
        db = get_db()

        if action == "register":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")

            if not username or not email or not password:
                error = "All fields are required."
            elif password != confirm:
                error = "Passwords do not match."
            elif len(password) < 6:
                error = "Password must be at least 6 characters."
            else:
                try:
                    db.execute(
                        "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                        (username, email, generate_password_hash(password))
                    )
                    db.commit()
                    user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
                    session["user_id"] = user["id"]
                    session["username"] = user["username"]
                    return redirect(url_for("dashboard"))
                except sqlite3.IntegrityError:
                    error = "Username or email already exists."

        else:  # login
            identifier = request.form.get("identifier", "").strip()
            password = request.form.get("password", "")
            user = db.execute(
                "SELECT * FROM users WHERE username=? OR email=?",
                (identifier, identifier)
            ).fetchone()
            if user and check_password_hash(user["password"], password):
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                return redirect(url_for("dashboard"))
            else:
                error = "Invalid credentials. Please try again."

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", username=session.get("username"))


@app.route("/report")
@login_required
def report_page():
    username = request.args.get("username", "")
    return render_template("report.html", target_username=username,
                           current_user=session.get("username"))


# ── API: Dashboard Stats ───────────────────────────────────────────────────────
@app.route("/api/dashboard-stats")
@login_required
def dashboard_stats():
    db = get_db()
    uid = session["user_id"]

    total = db.execute("SELECT COUNT(*) as c FROM comments WHERE user_id=?", (uid,)).fetchone()["c"]
    toxic = db.execute(
        "SELECT COUNT(*) as c FROM comments WHERE user_id=? AND label != 'Safe'", (uid,)
    ).fetchone()["c"]
    safe = total - toxic

    # Trend: last 7 days
    trend = []
    for i in range(6, -1, -1):
        day = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        row = db.execute(
            "SELECT COUNT(*) as c FROM comments WHERE user_id=? AND timestamp LIKE ?",
            (uid, f"{day}%")
        ).fetchone()
        trend.append({"date": day, "count": row["c"]})

    # Label distribution
    labels = db.execute(
        "SELECT label, COUNT(*) as c FROM comments WHERE user_id=? GROUP BY label", (uid,)
    ).fetchall()
    label_dist = {r["label"]: r["c"] for r in labels}

    # Top offenders
    offenders = db.execute("""
        SELECT username, COUNT(*) as cnt, AVG(score) as avg_s
        FROM comments
        WHERE user_id=? AND label != 'Safe'
        GROUP BY username
        ORDER BY cnt DESC LIMIT 10
    """, (uid,)).fetchall()
    offenders_list = [
        {"username": r["username"], "count": r["cnt"], "avg_score": round(r["avg_s"], 1)}
        for r in offenders
    ]

    # Recent flagged
    recent = db.execute("""
        SELECT username, comment, label, score, timestamp
        FROM comments
        WHERE user_id=? AND label != 'Safe'
        ORDER BY timestamp DESC LIMIT 20
    """, (uid,)).fetchall()
    recent_list = [dict(r) for r in recent]

    return jsonify({
        "total": total,
        "toxic": toxic,
        "safe": safe,
        "trend": trend,
        "label_distribution": label_dist,
        "top_offenders": offenders_list,
        "recent_flagged": recent_list,
    })


# ── API: Analyze Single/Bulk ──────────────────────────────────────────────────
@app.route("/api/analyze", methods=["POST"])
@login_required
def analyze():
    from models.toxicity_model import classify_comment
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    comments_input = data.get("comments", [])
    source = data.get("source", "manual")

    if isinstance(comments_input, str):
        # Single comment shorthand
        comments_input = [{"username": data.get("username", "anonymous"), "comment": comments_input}]

    if not comments_input:
        return jsonify({"error": "No comments to analyze"}), 400

    db = get_db()
    uid = session["user_id"]
    results = []

    for item in comments_input:
        username = item.get("username", "anonymous").strip() or "anonymous"
        comment_text = item.get("comment", "").strip()
        if not comment_text:
            continue

        analysis = classify_comment(comment_text)
        label = analysis["label"]
        score = analysis["score"]
        severity = analysis["severity"]

        # Store in DB
        db.execute(
            """INSERT INTO comments (user_id, username, comment, label, score, severity, source)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (uid, username, comment_text, label, score, severity, source)
        )

        # Update blacklist if toxic
        if label != "Safe":
            existing = db.execute(
                "SELECT * FROM blacklist WHERE username=?", (username,)
            ).fetchone()
            risk = _risk_level(score)
            if existing:
                new_count = existing["toxic_count"] + 1
                new_avg = (existing["avg_score"] * existing["toxic_count"] + score) / new_count
                db.execute(
                    """UPDATE blacklist SET toxic_count=?, avg_score=?, risk_level=?, last_seen=datetime('now')
                       WHERE username=?""",
                    (new_count, round(new_avg, 2), risk, username)
                )
            else:
                db.execute(
                    """INSERT INTO blacklist (username, toxic_count, avg_score, risk_level)
                       VALUES (?, 1, ?, ?)""",
                    (username, score, risk)
                )

        results.append({
            "username": username,
            "comment": comment_text,
            "label": label,
            "score": score,
            "severity": severity,
            "all_scores": analysis.get("all_scores", {}),
        })

    db.commit()
    return jsonify({"results": results, "analyzed": len(results)})


def _risk_level(avg_score: float) -> str:
    if avg_score >= 80:
        return "Critical"
    elif avg_score >= 60:
        return "High"
    elif avg_score >= 40:
        return "Medium"
    return "Low"


# ── API: CSV Upload ────────────────────────────────────────────────────────────
@app.route("/api/upload-csv", methods=["POST"])
@login_required
def upload_csv():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if not file.filename.endswith(".csv"):
        return jsonify({"error": "Only CSV files are accepted"}), 400

    content = file.read().decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(content))

    comments_input = []
    for row in reader:
        username = row.get("username") or row.get("Username") or "anonymous"
        comment = row.get("comment") or row.get("Comment") or row.get("text") or ""
        if comment.strip():
            comments_input.append({"username": username.strip(), "comment": comment.strip()})

    if not comments_input:
        return jsonify({"error": "No valid rows found. Ensure columns: username, comment"}), 400

    # Delegate to the same analyze logic
    from models.toxicity_model import classify_comment
    db = get_db()
    uid = session["user_id"]
    results = []

    for item in comments_input:
        username = item["username"]
        comment_text = item["comment"]
        analysis = classify_comment(comment_text)
        label = analysis["label"]
        score = analysis["score"]
        severity = analysis["severity"]

        db.execute(
            """INSERT INTO comments (user_id, username, comment, label, score, severity, source)
               VALUES (?, ?, ?, ?, ?, ?, 'csv')""",
            (uid, username, comment_text, label, score, severity)
        )
        if label != "Safe":
            _update_blacklist(db, username, score)

        results.append({
            "username": username,
            "comment": comment_text,
            "label": label,
            "score": score,
            "severity": severity,
        })

    db.commit()
    return jsonify({"results": results, "analyzed": len(results)})


def _update_blacklist(db, username, score):
    existing = db.execute("SELECT * FROM blacklist WHERE username=?", (username,)).fetchone()
    risk = _risk_level(score)
    if existing:
        new_count = existing["toxic_count"] + 1
        new_avg = (existing["avg_score"] * existing["toxic_count"] + score) / new_count
        db.execute(
            """UPDATE blacklist SET toxic_count=?, avg_score=?, risk_level=?, last_seen=datetime('now')
               WHERE username=?""",
            (new_count, round(new_avg, 2), risk, username)
        )
    else:
        db.execute(
            "INSERT INTO blacklist (username, toxic_count, avg_score, risk_level) VALUES (?, 1, ?, ?)",
            (username, score, risk)
        )


# ── API: Blacklist ─────────────────────────────────────────────────────────────
@app.route("/api/blacklist")
@login_required
def blacklist():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM blacklist ORDER BY toxic_count DESC LIMIT 50"
    ).fetchall()
    return jsonify([dict(r) for r in rows])


# ── API: User Comment History ──────────────────────────────────────────────────
@app.route("/api/user-history/<username>")
@login_required
def user_history(username):
    db = get_db()
    uid = session["user_id"]
    rows = db.execute(
        """SELECT * FROM comments WHERE user_id=? AND username=?
           ORDER BY timestamp DESC LIMIT 100""",
        (uid, username)
    ).fetchall()
    return jsonify([dict(r) for r in rows])


# ── API: Generate PDF Report ───────────────────────────────────────────────────
@app.route("/api/generate-report", methods=["POST"])
@login_required
def generate_report():
    data = request.get_json() or {}
    target_username = data.get("username", "")
    video_link = data.get("video_link", "")

    db = get_db()
    uid = session["user_id"]

    rows = db.execute(
        """SELECT * FROM comments
           WHERE user_id=? AND username=? AND label != 'Safe'
           ORDER BY timestamp DESC""",
        (uid, target_username)
    ).fetchall()

    if not rows:
        return jsonify({"error": "No toxic comments found for this user"}), 404

    blacklist_row = db.execute(
        "SELECT * FROM blacklist WHERE username=?", (target_username,)
    ).fetchone()

    # Generate PDF
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    from reportlab.lib.enums import TA_CENTER, TA_LEFT

    filename = f"report_{target_username}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(app.config["REPORTS_FOLDER"], filename)

    doc = SimpleDocTemplate(filepath, pagesize=letter,
                            rightMargin=0.75*inch, leftMargin=0.75*inch,
                            topMargin=0.75*inch, bottomMargin=0.75*inch)

    styles = getSampleStyleSheet()
    story = []

    # Title
    title_style = ParagraphStyle("Title", parent=styles["Title"],
                                  fontSize=20, textColor=colors.HexColor("#6C63FF"),
                                  spaceAfter=6, alignment=TA_CENTER)
    story.append(Paragraph("🛡️ CommentShield AI — Cyber Complaint Report", title_style))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y %H:%M')}",
                            ParagraphStyle("Sub", parent=styles["Normal"],
                                           fontSize=9, textColor=colors.grey, alignment=TA_CENTER)))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#6C63FF")))
    story.append(Spacer(1, 0.2*inch))

    # Offender Info
    heading = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13,
                              textColor=colors.HexColor("#FF4560"), spaceBefore=10, spaceAfter=4)
    story.append(Paragraph("Offender Information", heading))
    info_data = [
        ["Username", target_username],
        ["Total Toxic Comments", str(len(rows))],
        ["Risk Level", blacklist_row["risk_level"] if blacklist_row else "Unknown"],
        ["Average Toxicity Score", f"{blacklist_row['avg_score']:.1f}%" if blacklist_row else "N/A"],
        ["Last Seen", blacklist_row["last_seen"] if blacklist_row else "N/A"],
    ]
    if video_link:
        info_data.append(["Source / Video Link", video_link])

    info_table = Table(info_data, colWidths=[2.2*inch, 4.8*inch])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#1A1A2E")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#6C63FF")),
        ("TEXTCOLOR", (1, 0), (1, -1), colors.black),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#F8F8FF"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.2*inch))

    # Evidence Table
    story.append(Paragraph("Evidence Log — Toxic Comments", heading))
    ev_data = [["#", "Comment", "Label", "Score%", "Timestamp"]]
    for idx, row in enumerate(rows, 1):
        ev_data.append([
            str(idx),
            Paragraph(row["comment"][:120] + ("..." if len(row["comment"]) > 120 else ""),
                      ParagraphStyle("Cell", fontSize=8)),
            row["label"],
            f"{row['score']:.1f}%",
            row["timestamp"][:16],
        ])

    ev_table = Table(ev_data, colWidths=[0.3*inch, 3.5*inch, 1.1*inch, 0.7*inch, 1.4*inch])
    ev_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6C63FF")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#FFF0F0"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#DDDDDD")),
        ("ALIGN", (2, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(ev_table)
    story.append(Spacer(1, 0.3*inch))

    # Summary
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#CCCCCC")))
    story.append(Spacer(1, 0.1*inch))
    summary_text = (
        f"This report was automatically generated by CommentShield AI on "
        f"{datetime.now().strftime('%B %d, %Y')}. It documents {len(rows)} instance(s) of "
        f"harmful content posted by the user '{target_username}'. This report may be submitted "
        f"as evidence to platform support teams, cybercrime authorities, or legal counsel. "
        f"All data has been collected and analyzed using AI-powered toxicity detection."
    )
    story.append(Paragraph("Evidence Summary", heading))
    story.append(Paragraph(summary_text,
                            ParagraphStyle("Body", parent=styles["Normal"], fontSize=9,
                                           leading=14, textColor=colors.HexColor("#444444"))))
    story.append(Spacer(1, 0.2*inch))
    story.append(Paragraph(
        "🛡️ Powered by CommentShield AI — Fighting Cyberbullying with Machine Learning",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=8,
                       textColor=colors.HexColor("#6C63FF"), alignment=TA_CENTER)
    ))

    doc.build(story)
    return send_file(filepath, as_attachment=True, download_name=filename,
                     mimetype="application/pdf")


# ── API: YouTube Integration ───────────────────────────────────────────────────
@app.route("/api/youtube", methods=["POST"])
@login_required
def fetch_youtube():
    api_key = os.getenv("YOUTUBE_API_KEY", "")
    if not api_key:
        return jsonify({"error": "YouTube API key not configured. Add YOUTUBE_API_KEY to .env"}), 400

    data = request.get_json() or {}
    video_url = data.get("url", "")

    # Extract video ID
    match = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", video_url)
    if not match:
        return jsonify({"error": "Invalid YouTube URL"}), 400
    video_id = match.group(1)

    try:
        from googleapiclient.discovery import build
        youtube = build("youtube", "v3", developerKey=api_key)
        response = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=100,
            textFormat="plainText"
        ).execute()

        comments_input = []
        for item in response.get("items", []):
            snippet = item["snippet"]["topLevelComment"]["snippet"]
            comments_input.append({
                "username": snippet.get("authorDisplayName", "anonymous"),
                "comment": snippet.get("textDisplay", ""),
            })

        if not comments_input:
            return jsonify({"error": "No comments found on this video"}), 404

        # Analyze
        from models.toxicity_model import classify_comment
        db = get_db()
        uid = session["user_id"]
        results = []

        for item in comments_input:
            analysis = classify_comment(item["comment"])
            label = analysis["label"]
            score = analysis["score"]
            db.execute(
                """INSERT INTO comments (user_id, username, comment, label, score, severity, source)
                   VALUES (?, ?, ?, ?, ?, ?, 'youtube')""",
                (uid, item["username"], item["comment"], label, score, analysis["severity"])
            )
            if label != "Safe":
                _update_blacklist(db, item["username"], score)
            results.append({**item, "label": label, "score": score, "severity": analysis["severity"]})

        db.commit()
        return jsonify({"results": results, "analyzed": len(results), "video_id": video_id})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Run ────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5001))
    print(f"[CommentShield AI] Starting on http://localhost:{port} ...")
    # use_reloader=False prevents the Windows watchdog from crashing on stdlib .pyc changes
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
