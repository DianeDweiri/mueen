from database import get_connection


def request_approval(report_id, action):
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM approvals WHERE report_id = ? AND action = ? AND status = 'pending'",
        (report_id, action),
    ).fetchone()
    if row:
        conn.close()
        return {"approval_id": row["id"], "status": "pending"}
    cur = conn.execute(
        "INSERT INTO approvals (report_id, action) VALUES (?, ?)",
        (report_id, action),
    )
    conn.commit()
    approval_id = cur.lastrowid
    conn.close()
    return {"approval_id": approval_id, "status": "pending"}


def get_status(report_id, action):
    conn = get_connection()
    row = conn.execute(
        "SELECT status FROM approvals WHERE report_id = ? AND action = ? ORDER BY id DESC LIMIT 1",
        (report_id, action),
    ).fetchone()
    conn.close()
    return row["status"] if row else None


def is_approved(report_id, action):
    return get_status(report_id, action) == "approved"


def decide(approval_id, approved):
    status = "approved" if approved else "rejected"
    conn = get_connection()
    cur = conn.execute(
        "UPDATE approvals SET status = ?, decided_at = CURRENT_TIMESTAMP WHERE id = ? AND status = 'pending'",
        (status, approval_id),
    )
    conn.commit()
    changed = cur.rowcount
    conn.close()
    return bool(changed)

def mark_used(report_id, action):
    conn = get_connection()
    conn.execute(
        "UPDATE approvals SET status = 'used' WHERE report_id = ? AND action = ? AND status = 'approved'",
        (report_id, action),
    )
    conn.commit()
    conn.close()