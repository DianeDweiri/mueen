import os
import database

if os.path.exists("test.db"):
    os.remove("test.db")
database.DB_PATH = "test.db"

from database import init_db, get_connection
import followup
import approval
import email_tool
from agent import run_agent

init_db()
conn = get_connection()
conn.execute(
    "INSERT INTO reports (text, latitude, longitude) VALUES (?, ?, ?)",
    ("رجعت ع البيت لقيت الباب مفتوح ومكسور وناقصين اغراض", 32.55, 35.85),
)
conn.commit()
conn.close()

print("1:", run_agent(1))
print("answer:", followup.answer(1, True))
print("2:", run_agent(1))

conn = get_connection()
r = conn.execute("SELECT severity, summary FROM reports WHERE id = 1").fetchone()
print("severity:", r["severity"])
print("summary:", r["summary"])
a = conn.execute("SELECT id, status FROM approvals WHERE report_id = 1").fetchone()
conn.close()
print("approval:", dict(a))

input("اضغطي Enter لتوافقي كمشغّل...")
approval.decide(a["id"], True)
print("email:", email_tool.notify_agency(1))

conn = get_connection()
for row in conn.execute("SELECT decision, tool, reasoning FROM activity_log WHERE report_id = 1 ORDER BY id"):
    print(row["decision"], "|", row["tool"], "|", row["reasoning"][:70])
conn.close()