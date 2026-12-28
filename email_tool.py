import os

import requests
from dotenv import load_dotenv

from database import get_connection, log_step
from approval import is_approved, mark_used
import support
import email_render

load_dotenv()

BREVO_URL = "https://api.brevo.com/v3/smtp/email"

AGENCY_ENV = {
    "الأمن العام": "AGENCY_INBOX_AMN",
    "الدفاع المدني": "AGENCY_INBOX_CIVIL",
    "الإسعاف": "AGENCY_INBOX_AMBULANCE",
}


def _send_email(to, subject, body, html=None):
    resp = requests.post(
        BREVO_URL,
        headers={"api-key": os.getenv("BREVO_API_KEY", ""), "accept": "application/json"},
        json={
            "sender": {"name": "معين (تجريبي)", "email": os.getenv("MAIL_FROM")},
            "to": [{"email": to}],
            "subject": subject,
            "textContent": body,
            **({"htmlContent": html} if html else {}),
        },
        timeout=15,
    )
    resp.raise_for_status()


def notify_agency(report_id):
    if not is_approved(report_id, "notify_agency"):
        return {"sent": False, "reason": "no operator approval"}

    conn = get_connection()
    r = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    if r is None:
        conn.close()
        return {"sent": False, "reason": "report not found"}
    if r["status"] != "new":
        conn.close()
        return {"sent": False, "reason": "already sent or case closed"}

    agencies = [a for a in (r["agencies"] or "").split(",") if a]
    targets = [(a, os.getenv(AGENCY_ENV[a])) for a in agencies if a in AGENCY_ENV]
    targets = [(a, to) for a, to in targets if to]
    if not targets:
        conn.close()
        return {"sent": False, "reason": "no agency inbox: the operator must choose the agency"}

    cur = conn.execute(
        "UPDATE reports SET notified = 1 WHERE id = ? AND COALESCE(notified, 0) = 0",
        (report_id,),
    )
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        return {"sent": False, "reason": "alert already sent for this case"}

    lat, lon = r["latitude"], r["longitude"]
    map_link = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"
    body = (
        "رسالة تجريبية من نظام معين (لا توجد جهة حقيقية)\n\n"
        f"رقم البلاغ: {report_id}\n"
        f"النوع: {r['incident_type']}\n"
        f"الخطورة: {r['severity']}\n"
        f"النص: {r['text']}\n"
        f"الملخص: {r['summary']}\n"
        f"إصابات: {r['injuries']} | سلاح: {r['weapon']} | المبلّغ في خطر: {r['in_danger']}\n"
        f"الموقع: {lat}, {lon}\n"
        f"الخريطة: {map_link}\n"
    )

    names = []
    try:
        for agency, to in targets:
            try:
                subject, html_body, text_body = email_render.render(r, agency)
            except Exception:
                subject, html_body, text_body = (f"[تجريبي] بلاغ معين رقم {report_id} - {agency}", None, body)
            _send_email(to, subject, text_body, html_body)
            names.append(agency)
    except Exception as e:
        if not names:
            conn = get_connection()
            conn.execute("UPDATE reports SET notified = 0 WHERE id = ?", (report_id,))
            conn.commit()
            conn.close()
        log_step(report_id, "send agency alert", "notify_agency",
                 {"sent": bool(names), "agencies": names},
                 f"email failed: {type(e).__name__} {str(e)[:100]}")
        return {"sent": bool(names), "agencies": names,
                "reason": f"email failed: {type(e).__name__}"}

    conn = get_connection()
    conn.execute("UPDATE reports SET status = 'in_progress' WHERE id = ?", (report_id,))
    conn.commit()
    conn.close()

    log_step(report_id, "send agency alert", "notify_agency",
             {"sent": True, "agencies": names}, "operator approved")
    support.send_support(report_id, "agency_notified")
    return {"sent": True, "agencies": names, "status": "in_progress"}


def notify_update(report_id):
    if not is_approved(report_id, "notify_update"):
        return {"sent": False, "reason": "no operator approval"}

    conn = get_connection()
    r = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()
    if r is None:
        return {"sent": False, "reason": "report not found"}

    agencies = [a for a in (r["agencies"] or "").split(",") if a]
    targets = [(a, os.getenv(AGENCY_ENV[a])) for a in agencies if a in AGENCY_ENV]
    targets = [(a, to) for a, to in targets if to]
    if not targets:
        return {"sent": False, "reason": "no agency inbox"}

    lat, lon = r["latitude"], r["longitude"]
    body = (
        "تحديث على بلاغ سابق - رسالة تجريبية من نظام معين (لا توجد جهة حقيقية)\n\n"
        f"رقم البلاغ: {report_id}\n"
        f"النوع: {r['incident_type']}\n"
        f"الخطورة الآن: {r['severity']}\n"
        f"إصابات: {r['injuries']} | سلاح: {r['weapon']} | في خطر: {r['in_danger']}\n"
        f"الموقع: {lat}, {lon}\n"
        f"الخريطة: https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}\n"
    )
    try:
        for agency, to in targets:
            try:
                subject, html_body, text_body = email_render.render(r, agency, update=True)
            except Exception:
                subject, html_body, text_body = (f"[تجريبي] تحديث بلاغ معين رقم {report_id} - {agency}", None, body)
            _send_email(to, subject, text_body, html_body)
    except Exception as e:
        log_step(report_id, "send update alert", "notify_update",
                 {"sent": False}, f"email failed: {type(e).__name__} {str(e)[:100]}")
        return {"sent": False, "reason": f"email failed: {type(e).__name__}"}

    mark_used(report_id, "notify_update")
    names = [a for a, _ in targets]
    log_step(report_id, "send update alert", "notify_update",
             {"sent": True, "agencies": names}, "operator approved the update")
    return {"sent": True, "agencies": names, "update": True}