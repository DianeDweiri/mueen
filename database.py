import os
import sqlite3

from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "mueen.db")


def get_connection():
    folder = os.path.dirname(DB_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=10000")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn

def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            category TEXT,
            text TEXT,
            injuries INTEGER,
            weapon INTEGER,
            in_danger INTEGER,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'new'
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            decision TEXT,
            tool TEXT,
            result TEXT,
            reasoning TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            sender TEXT NOT NULL,
            text TEXT NOT NULL
        )
    """)

    """Empty every case table and restart the ids."""

    conn.execute("""
        CREATE TABLE IF NOT EXISTS approvals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        report_id INTEGER NOT NULL,
        action TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        requested_at TEXT DEFAULT CURRENT_TIMESTAMP,
        decided_at TEXT)
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            question TEXT NOT NULL,
            field TEXT NOT NULL,
            answer INTEGER,
            asked_at TEXT DEFAULT CURRENT_TIMESTAMP,
            answered_at TEXT
        )
    """)

    for col in ("severity TEXT", "summary TEXT", "agencies TEXT", "token TEXT", "incident_type TEXT", "location_source TEXT", "notified INTEGER DEFAULT 0"):
        try:
            conn.execute(f"ALTER TABLE reports ADD COLUMN {col}")
        except sqlite3.OperationalError:
            pass

    try:
        conn.execute("ALTER TABLE messages ADD COLUMN kind TEXT")
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()

def log_step(report_id, decision, tool, result, reasoning):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO activity_log (report_id, decision, tool, result, reasoning)
        VALUES (?, ?, ?, ?, ?)
        """,
        (report_id, decision, tool, str(result), reasoning),
    )
    conn.commit()
    conn.close()


def reset_cases():
    """Empty every case table and restart the ids."""
    conn = get_connection()
    for t in ("approvals", "questions", "messages", "activity_log", "reports"):
        conn.execute(f"DELETE FROM {t}")
    conn.execute(
        "DELETE FROM sqlite_sequence WHERE name IN "
        "('approvals', 'questions', 'messages', 'activity_log', 'reports')"
    )
    conn.commit()
    conn.close()