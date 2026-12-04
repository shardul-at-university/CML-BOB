# Study Task List

**Author:** Shardul Kulkarni
SRH University — Computer and Media Lab, 2026

A minimal web app built with **Python / Flask** and **SQLite** that lets you manage study tasks from a single browser page — no JavaScript, no extra libraries.

---

## Project Overview

| File | Purpose |
|------|---------|
| `app.py` | Flask application — routes, database logic |
| `templates/index.html` | Single Jinja2 template |
| `static/style.css` | Clean, simple stylesheet |
| `tasks.db` | SQLite database (auto-created on first run) |
| `requirements.txt` | Python dependencies |

**Features**
- Add a task with a title and due date
- Tasks are listed sorted by due date (soonest first)
- Mark a task **Done** — the title gets crossed out
- **Delete** a task permanently
- Counter at the top shows open vs. done tasks
- Empty titles are silently ignored

---

## Installation

1. **Clone or download** this project into a folder.

2. Create and activate a virtual environment (recommended):

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

---

## How to Run

```bash
python app.py
```

The app will:
- Create `tasks.db` automatically if it does not exist.
- Start Flask's development server.

---

## Open in Your Browser

```
http://localhost:5000
```

---

## Notes

- This is a development setup. Do **not** expose it to the public internet without a production-grade server (e.g. Gunicorn + Nginx).
- SQLite is stored in `tasks.db` in the project root; delete that file to reset all data.

---

## Repository

[https://github.com/shardul-at-university/CML-BOB](https://github.com/shardul-at-university/CML-BOB)
