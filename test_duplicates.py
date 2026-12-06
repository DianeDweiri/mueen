import os
import database

if os.path.exists("test.db"):
    os.remove("test.db")
database.DB_PATH = "test.db"

from database import init_db, get_connection
from tools import duplicates_check

init_db()
conn = get_connection()


def add(category, lat, lon):
    cur = conn.execute(
        "INSERT INTO reports (category, latitude, longitude) VALUES (?, ?, ?)",
        (category, lat, lon),
    )
    conn.commit()
    return cur.lastrowid


a = add("burglary", 32.5500, 35.8500)
b = add("burglary", 32.5505, 35.8503)   
c = add("burglary", 32.6000, 35.9000)  

print(duplicates_check(a))

d = add("burglary", 32.5503, 35.8501)  
print(duplicates_check(a))
conn.close()