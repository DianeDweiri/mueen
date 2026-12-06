import guard
from database import get_connection, log_step

LIBRARY = {
    "received": "وصل بلاغك. أنت لست وحدك.",
    "stay_safe": "إن أمكن، ابقَ في مكان تشعر فيه بالأمان. نحن معك هنا.",
    "operator_reviewing": "المشغّل يراجع بلاغك الآن، ونبقى معك هنا.",
    "thanks_for_answer": "شكراً لجوابك. ما زلنا نتابع حالتك.",
    "still_with_you": "أنا معك وما زلت أتابع حالتك.",
    "got_your_message": "وصلتني رسالتك وأضفتها إلى بلاغك.",
    "safe_place": "من الأفضل البقاء في مكان آمن بعيداً عن الخطر إن أمكن.",
    "official_number": "هذه نسخة تجريبية. إن كان هناك خطر الآن فالأفضل الاتصال بالرقم الرسمي للطوارئ.",
    "agency_notified": "تم إبلاغ الجهة المختصة. نبقى معك هنا.",
    "closed": "تم إغلاق بلاغك. نتمنى أن تكون بخير.",
}

FALLBACK_ORDER = ["got_your_message", "still_with_you", "safe_place"]
MAX_AGENT_MESSAGES = 20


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


def send_fallback_reply(report_id):
    for kind in FALLBACK_ORDER:
        res = send_support(report_id, kind)
        if res.get("sent"):
            return {"sent": True, "kind": kind}
    return {"sent": False, "reason": "all fixed replies already used"}


def send_chat(report_id, text):
    conn = get_connection()
    sent = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE report_id = ? AND sender = 'agent'", (report_id,)
    ).fetchone()[0]
    conn.close()
    if sent >= MAX_AGENT_MESSAGES:
        return {"sent": False, "reason": "message limit reached for this case"}

    ok, reason = guard.check_reply(text)
    if not ok:
        log_step(report_id, "chat reply blocked", "message_support_send",
                 {"blocked": reason}, "the guard rejected the agent's text")
        for kind in FALLBACK_ORDER:
            res = send_support(report_id, kind)
            if res.get("sent"):
                return {"sent": True, "kind": kind, "blocked_free_text": reason}
        return {"sent": False, "reason": "blocked: " + reason}

    conn = get_connection()
    dup = conn.execute(
        "SELECT 1 FROM messages WHERE report_id = ? AND sender = 'agent' AND text = ?",
        (report_id, text.strip()),
    ).fetchone()
    if dup:
        conn.close()
        return {"sent": False, "reason": "already sent"}
    conn.execute(
        "INSERT INTO messages (report_id, sender, text) VALUES (?, 'agent', ?)",
        (report_id, text.strip()),
    )
    conn.commit()
    conn.close()
    return {"sent": True, "free_text": True}