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
    conn.execute("""
        CREATE TABLE IF NOT EXISTS facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            agency TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL
        )
    """)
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
    seed_facilities()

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

SIMULATED_FACILITIES = [
    ("وحدة أمن تجريبية 1", "الأمن العام", 32.5560, 35.8470),
    ("وحدة أمن تجريبية 2", "الأمن العام", 32.5400, 35.8700),
    ("وحدة دفاع مدني تجريبية 1", "الدفاع المدني", 32.5520, 35.8600),
    ("وحدة دفاع مدني تجريبية 2", "الدفاع المدني", 32.5700, 35.8300),
    ("نقطة إسعاف تجريبية 1", "الإسعاف", 32.5480, 35.8550),
    ("نقطة إسعاف تجريبية 2", "الإسعاف", 32.5350, 35.8400),
    ("وحدة أمن تجريبية - عمّان", "الأمن العام", 31.9630, 35.9100),
    ("وحدة دفاع مدني تجريبية - عمّان", "الدفاع المدني", 31.9500, 35.9250),
    ("نقطة إسعاف تجريبية - عمّان", "الإسعاف", 31.9700, 35.8950),
    ("وحدة أمن تجريبية - الزرقاء", "الأمن العام", 32.0728, 36.0880),
    ("وحدة دفاع مدني تجريبية - الزرقاء", "الدفاع المدني", 32.0600, 36.1000),
    ("نقطة إسعاف تجريبية - الزرقاء", "الإسعاف", 32.0800, 36.0700),
    ("وحدة أمن تجريبية - العقبة", "الأمن العام", 29.5320, 35.0063),
    ("وحدة دفاع مدني تجريبية - العقبة", "الدفاع المدني", 29.5250, 35.0150),
    ("نقطة إسعاف تجريبية - العقبة", "الإسعاف", 29.5400, 34.9950),
]


def seed_facilities():
    conn = get_connection()
    have = {r["name"] for r in conn.execute("SELECT name FROM facilities")}
    for f in SIMULATED_FACILITIES:
        if f[0] not in have:
            conn.execute(
                "INSERT INTO facilities (name, agency, latitude, longitude) VALUES (?, ?, ?, ?)", f
            )
    conn.commit()
    conn.close()


def reset_cases():
    """Empty every case table and restart the ids. Facilities stay."""
    conn = get_connection()
    for t in ("approvals", "questions", "messages", "activity_log", "reports"):
        conn.execute(f"DELETE FROM {t}")
    conn.execute(
        "DELETE FROM sqlite_sequence WHERE name IN "
        "('approvals', 'questions', 'messages', 'activity_log', 'reports')"
    )
    conn.commit()
    conn.close()