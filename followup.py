from database import get_connection

ALLOWED_FIELDS = {"injuries", "weapon", "in_danger"}


def ask(report_id, question, field, current_severity):
    if field not in ALLOWED_FIELDS:
        return {"asked": False, "reason": "field not allowed"}
    if current_severity in ("عالية", "حرجة"):
        return {"asked": False, "reason": "severity already high: do not delay"}

    conn = get_connection()
    used = conn.execute(
        "SELECT COUNT(*) FROM questions WHERE report_id = ?", (report_id,)
    ).fetchone()[0]
    if used >= 1:
        conn.close()
        return {"asked": False, "reason": "one question per case already used"}

    conn.execute(
        "INSERT INTO questions (report_id, question, field) VALUES (?, ?, ?)",
        (report_id, question, field),
    )
    conn.execute(
        "INSERT INTO messages (report_id, sender, text) VALUES (?, 'agent', ?)",
        (report_id, question),
    )
    conn.commit()
    conn.close()
    return {"asked": True, "waiting_for_reporter": True}


def answer(report_id, answer_yes):
    conn = get_connection()
    q = conn.execute(
        "SELECT * FROM questions WHERE report_id = ? AND answer IS NULL ORDER BY id DESC LIMIT 1",
        (report_id,),
    ).fetchone()
    if q is None:
        conn.close()
        return {"ok": False, "reason": "no open question"}

    field = q["field"]
    if field not in ALLOWED_FIELDS:
        conn.close()
        return {"ok": False, "reason": "field not allowed"}

    value = 1 if answer_yes else 0
    conn.execute(
        "UPDATE questions SET answer = ?, answered_at = CURRENT_TIMESTAMP WHERE id = ?",
        (value, q["id"]),
    )
    conn.execute(f"UPDATE reports SET {field} = ? WHERE id = ?", (value, report_id))
    conn.execute(
        "INSERT INTO messages (report_id, sender, text) VALUES (?, 'reporter', ?)",
        (report_id, "نعم" if answer_yes else "لا"),
    )
    conn.commit()
    conn.close()
    return {"ok": True, "field": field, "value": value}