
import os
import re
import sqlite3
import joblib

from flask import Flask, render_template, request
from datetime import datetime

app = Flask(__name__)

MODEL_PATH = "models/email_model.pkl"
DB_PATH = "database/emails.db"

if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(
        "Train the model first using train_model.py"
    )

model = joblib.load(MODEL_PATH)

os.makedirs("database", exist_ok=True)

def init_db():
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS email_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT,
            subject TEXT,
            result TEXT,
            score INTEGER,
            reasons TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()

def get_reasons(text):
    text = text.lower()

    keywords = [
        "urgent",
        "verify your account",
        "password",
        "account suspended",
        "claim your prize",
        "winner",
        "immediately",
        "bank details",
        "confirm your account",
        "limited time"
    ]

    found = [word for word in keywords if word in text]

    return found

def analyze_email(sender, subject, body):

    combined_text = subject + " " + body

    # Get phishing probability from ML model
    probabilities = model.predict_proba([combined_text])[0]

    classes = list(model.classes_)
    phishing_index = classes.index(1)

    score = int(round(
        probabilities[phishing_index] * 100
    ))

    # Three-level classification
    if score >= 70:
        result = "Phishing"

    elif score <= 30:
        result = "Safe"

    else:
        result = "Suspicious"

    reasons = get_reasons(combined_text)

    return result, score, reasons

@app.route("/", methods=["GET", "POST"])
def index():

    result = None
    score = None
    reasons = []
    sender = ""
    subject = ""
    body = ""

    if request.method == "POST":

        sender = request.form.get("sender", "").strip()
        subject = request.form.get("subject", "").strip()
        body = request.form.get("body", "").strip()

        if not subject and not body:
            return render_template(
                "index.html",
                error="Please enter an email subject or body."
            )

        if len(subject) > 1000 or len(body) > 20000:
            return render_template(
                "index.html",
                error="Email content is too long."
            )

        if len(sender) > 320:
            return render_template(
                "index.html",
                error="Sender field is too long."
            )

        result, score, reasons = analyze_email(
            sender, subject, body
        )

        conn = sqlite3.connect(DB_PATH)

        conn.execute("""
            INSERT INTO email_history
            (sender, subject, result, score, reasons, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            sender,
            subject,
            result,
            score,
            ", ".join(reasons),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        conn.close()

    return render_template(
        "index.html",
        result=result,
        score=score,
        reasons=reasons,
        sender=sender,
        subject=subject,
        body=body
    )

@app.route("/history")
def history():

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    records = conn.execute("""
        SELECT * FROM email_history
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "history.html",
        records=records
    )



@app.route("/dashboard")
def dashboard():

    import json
    from datetime import datetime, timedelta

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Total email statistics
    total = conn.execute(
        "SELECT COUNT(*) FROM email_history"
    ).fetchone()[0]

    phishing = conn.execute(
        "SELECT COUNT(*) FROM email_history WHERE result='Phishing'"
    ).fetchone()[0]

    safe = conn.execute(
        "SELECT COUNT(*) FROM email_history WHERE result='Safe'"
    ).fetchone()[0]

    suspicious = conn.execute(
        "SELECT COUNT(*) FROM email_history WHERE result='Suspicious'"
    ).fetchone()[0]

    # Last 7 days activity
    dates = [
        (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        for i in range(6, -1, -1)
    ]

    daily_counts = []

    for day in dates:
        count = conn.execute(
            "SELECT COUNT(*) FROM email_history "
            "WHERE substr(created_at, 1, 10) = ?",
            (day,)
        ).fetchone()[0]

        daily_counts.append(count)

    # Recent email scans
    recent = conn.execute("""
        SELECT * FROM email_history
        ORDER BY id DESC
        LIMIT 5
    """).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        total=total,
        phishing=phishing,
        safe=safe,
        suspicious=suspicious,
        dates=json.dumps(dates),
        daily_counts=json.dumps(daily_counts),
        recent=recent
    )


@app.route("/api/model-metrics")
def model_metrics():

    import json

    metrics_path = "models/metrics.json"

    if not os.path.exists(metrics_path):
        return {
            "available": False,
            "message": "Model metrics not found"
        }

    with open(metrics_path, "r") as file:
        metrics = json.load(file)

    metrics["available"] = True

    return metrics

if __name__ == "__main__":
    init_db()
    app.run(debug=True)

