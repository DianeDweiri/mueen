import os
import database

if os.path.exists("test.db"):
    os.remove("test.db")
database.DB_PATH = "test.db"

from database import init_db, get_connection
from agent import run_agent

init_db()
conn = get_connection()
conn.execute(
    "INSERT INTO reports (text, latitude, longitude) VALUES (?, ?, ?)",
    ("في حدا بحاول يفتح الباب وانا لحالي بالبيت", 32.55, 35.85),
)
conn.commit()
conn.close()

for i in range(5):
    conn = get_connection()
    last = conn.execute("SELECT COALESCE(MAX(id), 0) FROM activity_log").fetchone()[0]
    conn.close()

    summary = run_agent(1)

    conn = get_connection()
    rows = conn.execute(
        "SELECT tool FROM activity_log WHERE id > ? ORDER BY id", (last,)
    ).fetchall()
    conn.close()

    print(f"run {i + 1}: {[r['tool'] for r in rows]}")
    print(summary[:300].replace("\n", " "))
    print("-----")