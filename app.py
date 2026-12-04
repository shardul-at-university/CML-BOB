"""
Study Task List — Flask + SQLite app.
Features: priority, filter bar, overdue highlight, counts, reminders, file attachments.
"""

import os
import uuid
import sqlite3
from datetime import datetime, date
from flask import (Flask, request, redirect, url_for,
                   render_template, g, send_from_directory, abort, jsonify)

app = Flask(__name__)
DB          = "tasks.db"
UPLOAD_DIR  = os.path.join(os.path.dirname(__file__), "uploads")
PRIORITIES  = ("High", "Medium", "Low")


# --- Database helpers ---

def get_db():
    """Open a database connection tied to the current request."""
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row  # access columns by name
    return g.db


@app.teardown_appcontext
def close_db(error):
    """Close the database connection after each request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create all tables and migrate existing databases."""
    os.makedirs(UPLOAD_DIR, exist_ok=True)   # ensure uploads folder exists
    db = sqlite3.connect(DB)

    db.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            due_date    TEXT    NOT NULL,
            priority    TEXT    NOT NULL DEFAULT 'Medium',
            reminder_at TEXT,
            done        INTEGER NOT NULL DEFAULT 0,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS attachments (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id       INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
            stored_name   TEXT    NOT NULL,  -- UUID filename on disk
            original_name TEXT    NOT NULL   -- name the user uploaded
        )
    """)

    # Migrate tasks columns that predate this version
    for col, definition in [
        ("priority",    "TEXT NOT NULL DEFAULT 'Medium'"),
        ("reminder_at", "TEXT"),
    ]:
        try:
            db.execute(f"ALTER TABLE tasks ADD COLUMN {col} {definition}")
        except sqlite3.OperationalError:
            pass  # column already exists

    db.commit()
    db.close()


# --- Helper: load attachments for a list of tasks ---

def load_attachments(db, task_ids):
    """Return a dict mapping task_id -> list of attachment rows."""
    if not task_ids:
        return {}
    placeholders = ",".join("?" * len(task_ids))
    rows = db.execute(
        f"SELECT * FROM attachments WHERE task_id IN ({placeholders})", task_ids
    ).fetchall()
    result = {tid: [] for tid in task_ids}
    for row in rows:
        result[row["task_id"]].append(row)
    return result


# --- Routes ---

@app.route("/", methods=["GET"])
def index():
    """Show tasks filtered by the active tab, plus counts, reminders, attachments."""
    active = request.args.get("filter", "all")
    today  = date.today().isoformat()
    now    = datetime.now().strftime("%Y-%m-%dT%H:%M")

    db = get_db()
    all_tasks = db.execute(
        "SELECT * FROM tasks ORDER BY due_date ASC, created_at ASC"
    ).fetchall()

    open_count    = sum(1 for t in all_tasks if not t["done"])
    done_count    = sum(1 for t in all_tasks if     t["done"])
    overdue_count = sum(1 for t in all_tasks if not t["done"] and t["due_date"] < today)

    # Reminders whose time has passed and task is not done
    due_reminders = [
        t["title"] for t in all_tasks
        if not t["done"] and t["reminder_at"] and t["reminder_at"] <= now
    ]

    # Filter
    if active == "open":
        tasks = [t for t in all_tasks if not t["done"]]
    elif active == "done":
        tasks = [t for t in all_tasks if t["done"]]
    elif active == "overdue":
        tasks = [t for t in all_tasks if not t["done"] and t["due_date"] < today]
    else:
        tasks = all_tasks

    # Load attachments for the visible tasks only
    task_ids     = [t["id"] for t in tasks]
    attachments  = load_attachments(db, task_ids)

    return render_template(
        "index.html",
        tasks=tasks,
        today=today,
        active=active,
        open_count=open_count,
        done_count=done_count,
        overdue_count=overdue_count,
        due_reminders=due_reminders,
        attachments=attachments,
    )


@app.route("/add", methods=["POST"])
def add():
    """Add a new task; ignore empty titles."""
    title       = request.form.get("title", "").strip()
    due_date    = request.form.get("due_date", "").strip()
    priority    = request.form.get("priority", "Medium")
    reminder_at = request.form.get("reminder_at", "").strip() or None
    if priority not in PRIORITIES:
        priority = "Medium"
    if title:
        db = get_db()
        db.execute(
            "INSERT INTO tasks (title, due_date, priority, reminder_at) VALUES (?, ?, ?, ?)",
            (title, due_date, priority, reminder_at)
        )
        db.commit()
    return redirect(url_for("index"))


@app.route("/done/<int:task_id>", methods=["POST"])
def mark_done(task_id):
    """Toggle a task between done and not done."""
    db   = get_db()
    task = db.execute("SELECT done FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if task:
        new_state = 0 if task["done"] else 1
        db.execute("UPDATE tasks SET done = ? WHERE id = ?", (new_state, task_id))
        db.commit()
    return redirect(url_for("index", filter=request.form.get("filter", "all")))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete(task_id):
    """Delete a task and all its attachments from disk."""
    db = get_db()
    # Remove stored files first
    rows = db.execute(
        "SELECT stored_name FROM attachments WHERE task_id = ?", (task_id,)
    ).fetchall()
    for row in rows:
        path = os.path.join(UPLOAD_DIR, row["stored_name"])
        if os.path.exists(path):
            os.remove(path)
    db.execute("DELETE FROM attachments WHERE task_id = ?", (task_id,))
    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    return redirect(url_for("index", filter=request.form.get("filter", "all")))


@app.route("/upload/<int:task_id>", methods=["POST"])
def upload(task_id):
    """Attach one or more files to a task."""
    db = get_db()
    # Verify the task exists
    if not db.execute("SELECT id FROM tasks WHERE id = ?", (task_id,)).fetchone():
        abort(404)

    files = request.files.getlist("files")  # multiple file inputs
    for f in files:
        if not f or not f.filename:
            continue
        original_name = f.filename
        # Store with a UUID name to avoid collisions and path traversal
        ext          = os.path.splitext(original_name)[1]
        stored_name  = uuid.uuid4().hex + ext
        f.save(os.path.join(UPLOAD_DIR, stored_name))
        db.execute(
            "INSERT INTO attachments (task_id, stored_name, original_name) VALUES (?, ?, ?)",
            (task_id, stored_name, original_name)
        )
    db.commit()
    return redirect(url_for("index", filter=request.form.get("filter", "all")))


@app.route("/files/<path:stored_name>")
def serve_file(stored_name):
    """Serve an uploaded file so the user can open it in the browser."""
    return send_from_directory(UPLOAD_DIR, stored_name, as_attachment=False)


@app.route("/delete_file/<int:attachment_id>", methods=["POST"])
def delete_file(attachment_id):
    """Remove a single attachment."""
    db  = get_db()
    row = db.execute(
        "SELECT stored_name FROM attachments WHERE id = ?", (attachment_id,)
    ).fetchone()
    if row:
        path = os.path.join(UPLOAD_DIR, row["stored_name"])
        if os.path.exists(path):
            os.remove(path)
        db.execute("DELETE FROM attachments WHERE id = ?", (attachment_id,))
        db.commit()
    return redirect(url_for("index", filter=request.form.get("filter", "all")))


@app.route("/api/reminders", methods=["GET"])
def api_reminders():
    """Return JSON list of due reminder titles (for the polling script)."""
    now = datetime.now().strftime("%Y-%m-%dT%H:%M")
    db  = get_db()
    rows = db.execute(
        "SELECT title FROM tasks WHERE done = 0 AND reminder_at IS NOT NULL AND reminder_at <= ?",
        (now,)
    ).fetchall()
    return jsonify([r["title"] for r in rows])


# --- Entry point ---

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
