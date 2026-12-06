from database import get_connection

FIELDS = ("injuries", "weapon", "in_danger")


def update_fact(report_id, field, value):
    if field not in FIELDS:
        return {"updated": False, "reason": "unknown field"}
    if not isinstance(value, bool):
        return {"updated": False, "reason": "value must be true or false"}
    conn = get_connection()
    row = conn.execute(f"SELECT {field} FROM reports WHERE id = ?", (report_id,)).fetchone()
    if row is None:
        conn.close()
        return {"updated": False, "reason": "report not found"}
    current = row[field]
    if current is not None and (bool(current) == value or bool(current)):
        conn.close()
        return {"updated": False, "reason": "fact already set, facts only go up"}
    conn.execute(f"UPDATE reports SET {field} = ? WHERE id = ?", (1 if value else 0, report_id))
    conn.commit()
    conn.close()
    return {"updated": True, "field": field, "value": value}