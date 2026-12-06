from database import get_connection

LIBRARY = {
    "received": "وصل بلاغك. أنت لست وحدك.",
    "operator_reviewing": "المشغّل يراجع بلاغك الآن، ونبقى معك هنا.",
    "thanks_for_answer": "شكراً لجوابك. ما زلنا نتابع حالتك.",
}


def send_support(report_id, kind):
    text = LIBRARY.get(kind)
    if text is None:
        return {"sent": False, "reason": "unknown message kind"}

    conn = get_connection()
    dup = conn.execute(
        "SELECT 1 FROM messages WHERE report_id = ? AND sender = 'agent' AND text = ?",
        (report_id, text),
    ).fetchone()
    if dup:
        conn.close()
        return {"sent": False, "reason": "already sent"}

    conn.execute(
        "INSERT INTO messages (report_id, sender, text) VALUES (?, 'agent', ?)",
        (report_id, text),
    )
    conn.commit()
    conn.close()
    return {"sent": True, "kind": kind}