import os
import time
import database

if os.path.exists("test.db"):
    os.remove("test.db")
database.DB_PATH = "test.db"

from database import init_db, get_connection
from agent import run_agent

TEXTS = [
    "سيارتي انسرقت من قدام البيت",
    "في حريق بالعمارة اللي جنبنا",
    "ابوي وقع ع الارض وما عم يرد",
    "شباب عم يتضاربوا قدام المحل",
    "رجعت ع البيت لقيت الباب مفتوح ومكسور وناقصين اغراض",
]

init_db()
for t in TEXTS:
    conn = get_connection()
    rid = conn.execute(
        "INSERT INTO reports (text, latitude, longitude) VALUES (?, 32.55, 35.85)", (t,)
    ).lastrowid
    conn.commit()
    conn.close()

    out = run_agent(rid)

    conn = get_connection()
    r = conn.execute("SELECT severity, incident_type FROM reports WHERE id = ?", (rid,)).fetchone()
    q = conn.execute("SELECT question FROM questions WHERE report_id = ?", (rid,)).fetchone()
    conn.close()

    print(t)
    print("  ->", r["incident_type"], "|", r["severity"], "|", out[:40] if out else out)
    print("  question:", q["question"] if q else "(none)")
    time.sleep(40)