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
    "crisis_notice_debris": "في ظل الظروف الراهنة: التزم بتعليمات الأمن العام الأردني وصافرات الإنذار، وتابع الأخبار من مصادرها الرسمية فقط. لا تلمس أي شظايا أو أجسام مشبوهة وابتعد عنها، وبلّغ عنها وعن أي إصابات. (معين نسخة تجريبية ولا يغني عن الجهات الرسمية.)",
    "crisis_notice_panic": "في ظل الظروف الراهنة: التزم بتعليمات الأمن العام الأردني، وتابع الأخبار من مصادرها الرسمية فقط، ولا تنشر أو تتداول أي إشاعة قبل التأكد منها. (معين نسخة تجريبية ولا يغني عن الجهات الرسمية.)",
    "no_reply": "ما وصلنا ردّ منك، ولا بأس بذلك. إن كان الرد صعباً الآن فلا داعي للقلق، فقد أرسلنا ملف بلاغك إلى المشغّل ليراجعه.",
}

FALLBACK_ORDER = ["got_your_message", "still_with_you", "safe_place"]
MAX_AGENT_MESSAGES = 20
_blocked = {}
MAX_REWRITES = 2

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
        n = _blocked.get(report_id, 0) + 1
        log_step(report_id, "chat reply blocked", "chat_reply",
                 {"blocked": reason, "attempt": n}, "the guard rejected the agent's text")
        if n <= MAX_REWRITES:
            _blocked[report_id] = n
            return {
                "sent": False,
                "blocked": True,
                "reason": reason,
                "instruction": "Write a NEW reply in your own words that avoids this problem.",
            }
        _blocked.pop(report_id, None)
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
        return {"sent": False, "reason": "already sent: write it with different words"}
    conn.execute(
        "INSERT INTO messages (report_id, sender, text) VALUES (?, 'agent', ?)",
        (report_id, text.strip()),
    )
    conn.commit()
    conn.close()
    _blocked.pop(report_id, None)
    return {"sent": True, "free_text": True}