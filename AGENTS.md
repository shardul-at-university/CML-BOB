# Study Task List — Project Rules for IBM Bob

**Author:** Shardul Kulkarni
SRH University — Computer and Media Lab, 2026

## Stack
- **Backend:** Python 3, Flask, SQLite (stdlib `sqlite3`)
- **Frontend:** Jinja2 HTML template, CSS, inline JavaScript (in-page reminder banner + polling only)
- **Database file:** `tasks.db` (auto-created at startup via `init_db()`)

## Project layout
```
app.py                  # all Flask routes and DB logic
templates/index.html    # single Jinja2 template
static/style.css        # stylesheet
uploads/                # uploaded attachment files (git-ignored)
requirements.txt        # Flask only
README.md               # setup and usage guide
AGENTS.md               # this file — project rules for Bob
tasks.db                # SQLite database (git-ignored)
```

## Coding rules
- Keep all Python in `app.py`; do not split into multiple modules unless asked.
- Keep all HTML in `templates/index.html`; do not add more templates unless asked.
- JavaScript is limited to: (a) the reminder banner + 30-second polling loop, (b) dismissing the banner.
- Do not add new Python dependencies beyond Flask.
- Ignore empty task titles — the `/add` route must silently skip them.
- Always validate priority values against the `PRIORITIES` tuple before inserting.
- Use parameterized SQL queries (`?` placeholders) — never string-format SQL.
- The `init_db()` function must be safe to call repeatedly (`CREATE TABLE IF NOT EXISTS`, `ALTER TABLE … ADD COLUMN` with `try/except`).
- File uploads: store with a UUID filename in `uploads/`; record original name in the `attachments` table.
- Deleting a task must also delete its attachment files from disk and rows from `attachments`.

## Database schema — tasks
| Column      | Type    | Notes                                       |
|-------------|---------|---------------------------------------------|
| id          | INTEGER | Primary key, autoincrement                  |
| title       | TEXT    | Not null                                    |
| due_date    | TEXT    | ISO format YYYY-MM-DD                       |
| priority    | TEXT    | 'High' / 'Medium' / 'Low'                   |
| reminder_at | TEXT    | ISO datetime YYYY-MM-DDTHH:MM, nullable     |
| done        | INTEGER | 0 = open, 1 = done                          |
| created_at  | TEXT    | Set by SQLite default datetime              |

## Database schema — attachments
| Column        | Type    | Notes                                   |
|---------------|---------|-----------------------------------------|
| id            | INTEGER | Primary key, autoincrement              |
| task_id       | INTEGER | FK → tasks.id                           |
| stored_name   | TEXT    | UUID filename saved to uploads/         |
| original_name | TEXT    | Filename the user uploaded              |

## Routes
| Method | Path                        | Action                              |
|--------|-----------------------------|-------------------------------------|
| GET    | /                           | List tasks (filter, counts)         |
| POST   | /add                        | Add a task                          |
| POST   | /done/<id>                  | Toggle done                         |
| POST   | /delete/<id>                | Delete task + attachments           |
| POST   | /upload/<id>                | Upload files to a task              |
| GET    | /files/<stored_name>        | Serve an attachment                 |
| POST   | /delete_file/<id>           | Remove one attachment               |
| GET    | /api/reminders              | JSON list of due reminder titles    |

## Acceptance criteria for any change
1. `python -c "import py_compile; py_compile.compile('app.py')"` must succeed.
2. `init_db()` must run without error on a fresh and an existing database.
3. Adding a task, marking done, and deleting must all redirect back to the correct filter.
4. Overdue tasks (due_date < today, not done) must show a red border and "Overdue!" label.
5. The filter tabs (All / Open / Done / Overdue) must show only the correct subset of tasks.
6. The counter badges at the top must reflect the actual totals across all tasks (not just the filtered view).
7. When any task has reminder_at <= now and is not done, an in-page banner appears (not a browser alert). The banner is checked on load and every 30 seconds via `/api/reminders`.
8. Files upload, appear as links, and open correctly; deleting a task removes its files from disk.

## Running the app
```bash
pip install -r requirements.txt
python app.py
# open http://localhost:5000
```
