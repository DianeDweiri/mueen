from database import init_db, log_step, get_connection

init_db()
log_step(1, "classify the report", "incident_classify", {"type": "تهديد"}, "first step")

rows = get_connection().execute("SELECT * FROM activity_log").fetchall()
for r in rows:
    print(dict(r))