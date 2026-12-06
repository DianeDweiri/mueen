import os
import database

if os.path.exists("test.db"):
    os.remove("test.db")
database.DB_PATH = "test.db"

from database import init_db, get_connection
import followup

init_db()
conn = get_connection()
for _ in range(2):
    conn.execute("INSERT INTO reports (text, latitude, longitude) VALUES ('x', 32.55, 35.85)")
conn.commit()
conn.close()

q = "هل في حدا داخل البيت؟"
print("1", followup.ask(1, q, "in_danger", "متوسطة"))
print("2", followup.ask(1, q, "in_danger", "متوسطة"))
print("3", followup.ask(2, q, "in_danger", "عالية"))
print("4", followup.ask(2, q, "password", "متوسطة"))
print("5", followup.answer(1, True))
print("6", followup.answer(1, True))

conn = get_connection()
print("in_danger =", conn.execute("SELECT in_danger FROM reports WHERE id = 1").fetchone()[0])
for m in conn.execute("SELECT sender, text FROM messages ORDER BY id"):
    print(m["sender"], "|", m["text"])
conn.close()