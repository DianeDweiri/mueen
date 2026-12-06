import os
import database

if os.path.exists("test.db"):
    os.remove("test.db")
database.DB_PATH = "test.db"

from database import init_db
from approval import request_approval, decide, is_approved

init_db()

print(is_approved(1, "notify_agency"))
a = request_approval(1, "notify_agency")
print(is_approved(1, "notify_agency"))
decide(a["approval_id"], True)
print(is_approved(1, "notify_agency"))