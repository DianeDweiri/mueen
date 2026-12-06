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

print(run_agent(1))

conn = get_connection()
for r in conn.execute("SELECT tool, reasoning, result FROM activity_log ORDER BY id"):
    print(r["tool"], "|", r["reasoning"], "|", r["result"][:120])
conn.close()