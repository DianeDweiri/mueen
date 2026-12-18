"""Reporter silence rule. The code (not the model) escalates a case when the
reporter does not answer the follow-up question within NO_ANSWER_SECONDS."""
import os

import approval
import rules
import support
from database import get_connection, log_step

NO_ANSWER_SECONDS = int(os.getenv("NO_ANSWER_SECONDS", "60"))
_NEXT = {"منخفضة": "متوسطة", "متوسطة": "عالية", "عالية": "حرجة", "حرجة": "حرجة"}


def _clean(t):
    return (t or "").replace("<", "(").replace(">", ")")


def check():
    try:
        _check()
    except Exception as e:  # never break the endpoints that call this
        print("[silence]", type(e).__name__, str(e)[:120])


def _check():
    conn = get_connection()
    rows = conn.execute(
        """SELECT q.id AS qid, q.question AS question, r.id AS rid,
                  r.severity AS severity, r.text AS text, r.category AS category
           FROM questions q JOIN reports r ON r.id = q.report_id
           WHERE q.answer IS NULL
             AND r.status NOT IN ('closed', 'in_progress')
             AND COALESCE(r.silent, 0) = 0
             AND q.asked_at <= datetime('now', ?)""",
        ("-%d seconds" % NO_ANSWER_SECONDS,),
    ).fetchall()
    conn.close()
    for row in rows:
        _handle(dict(row))


def _handle(row):
    rid = row["rid"]
    conn = get_connection()
    claim = conn.execute(
        "UPDATE questions SET answer = -2, answered_at = CURRENT_TIMESTAMP "
        "WHERE id = ? AND answer IS NULL",
        (row["qid"],),
    )
    if claim.rowcount == 0:      # another request already handled it
        conn.commit()
        conn.close()
        return
    cur = row["severity"] if row["severity"] in rules.SEVERITY_ORDER else "منخفضة"
    new_sev = rules.raise_to(cur, _NEXT[cur])   # raises one step, never lowers
    note = ("تنبيه: لم يردّ المبلّغ على سؤال «%s» خلال %d ثانية. "
            "قد يكون غير قادر على الرد أو في خطر. نص البلاغ: %s"
            % (_clean(row["question"]), NO_ANSWER_SECONDS,
               _clean(row["text"] or row["category"])[:300]))
    conn.execute(
        "UPDATE reports SET silent = 1, severity = ?, "
        "summary = ? || CASE WHEN summary IS NULL OR summary = '' THEN '' "
        "ELSE char(10) || summary END WHERE id = ?",
        (new_sev, note, rid),
    )
    conn.commit()
    conn.close()
    approval.request_approval(rid, "notify_agency")
    support.send_support(rid, "no_reply")
    log_step(rid, "no answer", "none",
             {"seconds": NO_ANSWER_SECONDS, "severity": new_sev},
             "لم يرد المبلّغ خلال المهلة، فرفع الكود الخطورة درجة وأرسل الملف للمشغّل")
