import os
from datetime import datetime, date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///edupilot.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(100), default="General")
    due_date = db.Column(db.String(20), default="")
    priority = db.Column(db.String(20), default="Medium")
    status = db.Column(db.String(20), default="Pending")

class Syllabus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    extracted_text = db.Column(db.Text, default="")
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

class QuizResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    topic = db.Column(db.String(150), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class AgentLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    agent = db.Column(db.String(100), nullable=False)
    task = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(30), default="Completed")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def log_agent(agent, task, status="Completed"):
    db.session.add(AgentLog(user_id=session["user_id"], agent=agent, task=task, status=status))
    db.session.commit()

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Enter your name, a valid email and a password of at least 6 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("That email is already registered.", "danger")
        else:
            user = User(name=name, email=email, password=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            session["user_id"] = user.id
            session["user_name"] = user.name
            flash("Account created. Welcome to EduPilot AI!", "success")
            return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["user_name"] = user.name
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    uid = session["user_id"]
    tasks = Task.query.filter_by(user_id=uid).order_by(Task.id.desc()).limit(5).all()
    all_tasks = Task.query.filter_by(user_id=uid).all()
    completed = sum(1 for t in all_tasks if t.status == "Completed")
    quizzes = QuizResult.query.filter_by(user_id=uid).order_by(QuizResult.id.desc()).limit(5).all()
    avg = round(sum((q.score / q.total) * 100 for q in QuizResult.query.filter_by(user_id=uid).all() if q.total) /
                max(1, QuizResult.query.filter_by(user_id=uid).count()))
    return render_template("dashboard.html", tasks=tasks, completed=completed,
                           task_count=len(all_tasks), quizzes=quizzes, average=avg)

@app.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            db.session.add(Task(user_id=session["user_id"], title=title,
                subject=request.form.get("subject", "General"),
                due_date=request.form.get("due_date", ""),
                priority=request.form.get("priority", "Medium")))
            db.session.commit()
            log_agent("Study Planner Agent", "Added a study task: " + title)
            flash("Task added.", "success")
        return redirect(url_for("tasks"))
    items = Task.query.filter_by(user_id=session["user_id"]).order_by(Task.id.desc()).all()
    return render_template("tasks.html", tasks=items)

@app.route("/task/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id):
    item = Task.query.filter_by(id=task_id, user_id=session["user_id"]).first_or_404()
    item.status = "Completed" if item.status != "Completed" else "Pending"
    db.session.commit()
    return redirect(url_for("tasks"))

@app.route("/task/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    item = Task.query.filter_by(id=task_id, user_id=session["user_id"]).first_or_404()
    db.session.delete(item)
    db.session.commit()
    flash("Task deleted.", "success")
    return redirect(url_for("tasks"))

@app.route("/syllabus", methods=["GET", "POST"])
@login_required
def syllabus():
    if request.method == "POST":
        file = request.files.get("pdf")
        if not file or not file.filename:
            flash("Choose a PDF file first.", "warning")
            return redirect(url_for("syllabus"))
        if not file.filename.lower().endswith(".pdf"):
            flash("Only PDF files are accepted.", "danger")
            return redirect(url_for("syllabus"))
        safe_name = secure_filename(file.filename)
        stored_name = f'{session["user_id"]}_{int(datetime.utcnow().timestamp())}_{safe_name}'
        path = os.path.join(app.config["UPLOAD_FOLDER"], stored_name)
        file.save(path)
        extracted = ""
        try:
            import fitz
            doc = fitz.open(path)
            extracted = "\n".join(page.get_text() for page in doc)
            doc.close()
            status = "Text extracted" if extracted.strip() else "No selectable text (possibly scanned PDF)"
        except Exception as exc:
            status = "Extraction unavailable: " + str(exc)[:120]
        record = Syllabus(user_id=session["user_id"], filename=safe_name, extracted_text=extracted)
        db.session.add(record)
        db.session.commit()
        log_agent("Syllabus Analyzer Agent", f"Processed {safe_name}: {status}")
        flash(status, "success" if extracted.strip() else "warning")
        return redirect(url_for("syllabus"))
    docs = Syllabus.query.filter_by(user_id=session["user_id"]).order_by(Syllabus.id.desc()).all()
    return render_template("syllabus.html", documents=docs)

@app.route("/tutor", methods=["GET", "POST"])
@login_required
def tutor():
    answer = None
    question = ""
    if request.method == "POST":
        question = request.form.get("question", "").strip()
        if question:
            api_key = os.getenv("GEMINI_API_KEY", "")
            if api_key:
                try:
                    from google import genai
                    client = genai.Client(api_key=api_key)
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents="Explain this academic question in simple student-friendly language with an example: " + question
                    )
                    answer = response.text
                    log_agent("AI Tutor Agent", "Answered a student question using Gemini")
                except Exception as exc:
                    answer = "Gemini connection failed. Check your API key and internet connection. Error: " + str(exc)[:200]
            else:
                answer = ("DEMO MODE: No Gemini API key is configured, so this is a guidance response, not a live AI answer. "
                          "Break the question into definitions, key points, an example, and a short summary. "
                          "Your question was: " + question)
                log_agent("AI Tutor Agent", "Handled a question in clearly labelled demo mode")
    return render_template("tutor.html", answer=answer, question=question)

QUESTIONS = [
    {"q":"Which component manages the execution of processes?", "choices":["CPU scheduler","Compiler","File","Browser"], "answer":0, "why":"The CPU scheduler selects a process from the ready queue."},
    {"q":"Which SQL command retrieves records?", "choices":["INSERT","SELECT","DELETE","UPDATE"], "answer":1, "why":"SELECT is used to retrieve data from a database."},
    {"q":"Which data structure follows FIFO?", "choices":["Stack","Tree","Queue","Graph"], "answer":2, "why":"A queue follows First In, First Out."},
    {"q":"HTML is mainly used to:", "choices":["Style a page","Structure web content","Store passwords","Run SQL"], "answer":1, "why":"HTML defines the structure and content of a web page."},
    {"q":"Which Python keyword defines a function?", "choices":["func","define","def","function"], "answer":2, "why":"Python uses the def keyword to define functions."}
]

@app.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz():
    result = None
    if request.method == "POST":
        score = 0
        details = []
        for i, q in enumerate(QUESTIONS):
            selected = request.form.get(f"q{i}", "")
            correct = selected.isdigit() and int(selected) == q["answer"]
            score += int(correct)
            details.append({"question": q["q"], "correct": correct, "explanation": q["why"],
                            "chosen": q["choices"][int(selected)] if selected.isdigit() and int(selected) < 4 else "Not answered",
                            "answer": q["choices"][q["answer"]]})
        result = {"score": score, "total": len(QUESTIONS), "details": details}
        db.session.add(QuizResult(user_id=session["user_id"], topic="General Knowledge Quiz",
                                  score=score, total=len(QUESTIONS)))
        db.session.commit()
        log_agent("Quiz Generator Agent", "Evaluated a quiz and saved the result")
    return render_template("quiz.html", questions=QUESTIONS, result=result)

@app.route("/analytics")
@login_required
def analytics():
    uid = session["user_id"]
    results = QuizResult.query.filter_by(user_id=uid).order_by(QuizResult.id.desc()).all()
    logs = AgentLog.query.filter_by(user_id=uid).order_by(AgentLog.id.desc()).limit(10).all()
    labels = [r.created_at.strftime("%d %b") for r in reversed(results)]
    scores = [round(r.score / r.total * 100) for r in reversed(results) if r.total]
    return render_template("analytics.html", results=results, logs=logs, labels=labels, scores=scores)

@app.route("/health")
def health():
    return jsonify({"status": "ok", "application": "EduPilot AI"})

@app.errorhandler(413)
def too_large(_):
    flash("File is too large. Maximum upload size is 10 MB.", "danger")
    return redirect(url_for("syllabus"))

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
