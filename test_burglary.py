import os
import time
import database

if os.path.exists("test.db"):
    os.remove("test.db")
database.DB_PATH = "test.db"

from database import init_db, get_connection
import followup
from agent import run_agent, tool_incident_classify

TEXT = "رجعت ع البيت لقيت الباب مفتوح ومكسور وناقصين اغراض"


def last_log_id():
    conn = get_connection()
    n = conn.execute("SELECT COALESCE(MAX(id), 0) FROM activity_log").fetchone()[0]
    conn.close()
    return n


def tools_since(last_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT tool FROM activity_log WHERE id > ? AND tool != 'none' ORDER BY id",
        (last_id,),
    ).fetchall()
    conn.close()
    return [r["tool"] for r in rows]


init_db()

for attempt in range(1, 4):
    if attempt > 1:
        time.sleep(40)

    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO reports (text, latitude, longitude) VALUES (?, ?, ?)",
        (TEXT, 32.55, 35.85),
    )
    conn.commit()
    rid = cur.lastrowid
    conn.close()

    print(f"=== attempt {attempt} (case {rid}) ===")
    mark = last_log_id()
    out1 = run_agent(rid) or ""
    print("phase 1 tools:", tools_since(mark))
    print("phase 1 result:", out1[:120].replace("\n", " "))

    if out1 != "waiting for reporter":
        print("-> the agent did not ask a question")
        continue

    conn = get_connection()
    q = conn.execute(
        "SELECT question, field FROM questions WHERE report_id = ? ORDER BY id DESC LIMIT 1",
        (rid,),
    ).fetchone()
    conn.close()
    print("agent asked:", q["question"], "| sets:", q["field"])
    print("reporter answers:", followup.answer(rid, True))
    mark = last_log_id()
    out2 = run_agent(rid) or ""
    print("phase 2 tools:", tools_since(mark))
    print("phase 2 result:", out2[:200].replace("\n", " "))
    print("code verdict:", tool_incident_classify(rid))

    conn = get_connection()
    print("questions stored:", conn.execute(
        "SELECT COUNT(*) FROM questions WHERE report_id = ?", (rid,)
    ).fetchone()[0])
    conn.close()

    conn = get_connection()
    print("stops refused by code:", conn.execute(
        "SELECT COUNT(*) FROM activity_log WHERE report_id = ? AND decision LIKE '%stop refused%'",
        (rid,),
    ).fetchone()[0])
    conn.close()