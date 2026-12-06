import os
import database

if os.path.exists("test.db"):
    os.remove("test.db")
database.DB_PATH = "test.db"

from database import init_db, get_connection
from approval import request_approval, decide
from email_tool import notify_agency

init_db()
conn = get_connection()
conn.execute(
    "INSERT INTO reports (category, text, in_danger, latitude, longitude) VALUES (?, ?, ?, ?, ?)",
    ("تهديد", "شخص داخل البيت وفي حدا بيحاول يفتح الباب", 1, 32.55, 35.85),
)
conn.commit()
conn.close()

print(notify_agency(1))                 # no approval yet

a = request_approval(1, "notify_agency")
print(notify_agency(1))                 # still pending

decide(a["approval_id"], True)
print(notify_agency(1))                 # approved: really sends