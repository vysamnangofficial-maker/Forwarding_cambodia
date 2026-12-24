import hmac, os
from datetime import date, datetime, timedelta, timezone
from flask import Flask, abort, redirect, render_template, request, send_from_directory, session, url_for
from flask_sqlalchemy import SQLAlchemy

ON_RENDER = bool(os.getenv("RENDER"))
PASSWORD = os.getenv("APP_PASSWORD", "" if ON_RENDER else "admin")
if not PASSWORD:
    raise RuntimeError("Set APP_PASSWORD")

db_url = os.getenv("DATABASE_URL") or "sqlite:///notes.db"
for prefix in ("postgres://", "postgresql://"):
    if db_url.startswith(prefix):
        db_url = "postgresql+psycopg://" + db_url[len(prefix):]

app = Flask(__name__, static_folder=None, template_folder=".")
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY") or os.urandom(32),
    SQLALCHEMY_DATABASE_URI=db_url,
    SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=ON_RENDER,
    PERMANENT_SESSION_LIFETIME=timedelta(days=14),
)
db = SQLAlchemy(app)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    co_no = db.Column(db.String(80), default="")
    company = db.Column(db.String(150), default="")
    note = db.Column(db.Text, default="")
    due = db.Column(db.Date)
    done = db.Column(db.Boolean, default=False, nullable=False)

with app.app_context():
    db.create_all()

def today():
    return datetime.now(timezone(timedelta(hours=7))).date()

# Only these files are public; app.py and others are never served
@app.get("/static/<any('style.css', 'logo.png', 'truck.jpg'):filename>", endpoint="static")
def assets(filename):
    return send_from_directory(app.root_path, filename)

@app.before_request
def require_login():
    if request.endpoint not in ("login", "static") and not session.get("ok"):
        return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = False
    if request.method == "POST":
        if hmac.compare_digest(request.form.get("password", "").encode(), PASSWORD.encode()):
            session.permanent = True
            session["ok"] = True
            return redirect(url_for("index"))
        error = True
    return render_template("index.html", login=True, error=error)

@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.get("/")
def index():
    show = request.args.get("show", "pending")
    q = request.args.get("q", "").strip()
    query = Task.query
    if q:
        query = query.filter(db.or_(*[c.icontains(q, autoescape=True)
                for c in (Task.title, Task.co_no, Task.company, Task.note)]))
    counts = {"pending": query.filter_by(done=False).count(),
              "done": query.filter_by(done=True).count()}
    counts["all"] = counts["pending"] + counts["done"]
    if show in ("pending", "done"):
        query = query.filter_by(done=show == "done")
    tasks = query.order_by(Task.done, Task.due.is_(None), Task.due, Task.id.desc()).all()
    return render_template("index.html", tasks=tasks, counts=counts, show=show, q=q,
                           today=today(), temporary=ON_RENDER and db_url.startswith("sqlite"))

def fill(task):
    f = request.form
    task.title = f.get("title", "").strip()[:200]
    task.co_no = f.get("co_no", "").strip()[:80]
    task.company = f.get("company", "").strip()[:150]
    task.note = f.get("note", "").strip()
    try:
        task.due = date.fromisoformat(f.get("due", ""))
    except ValueError:
        task.due = None
    return bool(task.title)

def back():
    return redirect(url_for("index", show=request.args.get("show", "pending"), q=request.args.get("q") or None))

@app.post("/add")
def add():
    task = Task()
    if fill(task):
        db.session.add(task)
        db.session.commit()
    return back()

@app.post("/<int:task_id>/<action>")
def change(task_id, action):
    task = db.get_or_404(Task, task_id)
    if action == "toggle":
        task.done = not task.done
    elif action == "delete":
        db.session.delete(task)
    elif action == "edit":
        if not fill(task):
            db.session.rollback()
            return back()
    else:
        abort(404)
    db.session.commit()
    return back()
