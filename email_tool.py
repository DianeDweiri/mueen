import os
import smtplib
from email.message import EmailMessage

import requests
from dotenv import load_dotenv

from database import get_connection, log_step
from approval import is_approved
import support

load_dotenv()

AGENCY_ENV = {
    "الأمن العام": "AGENCY_INBOX_AMN",
    "الدفاع المدني": "AGENCY_INBOX_CIVIL",
    "الإسعاف": "AGENCY_INBOX_AMBULANCE",
}


def send_one(to, subject, body):
    api_key = os.getenv("RESEND_API_KEY")
    if api_key:
        resp = requests.post(
            "https://api.resend.com/emails",
            headers={"Authorization": "Bearer " + api_key},
            json={
                "from": os.getenv("EMAIL_FROM", "onboarding@resend.dev"),
                "to": [to],
                "subject": subject,
                "text": body,
            },
            timeout=15,
        )
        resp.raise_for_status()
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = os.getenv("SMTP_USER")
    msg["To"] = to
    msg.set_content(body)
    with smtplib.SMTP_SSL(
        os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT")), timeout=15
    ) as server:
        server.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
        server.send_message(msg)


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
            send_one(to, f"[تجريبي] بلاغ معين رقم {report_id} - {agency}", body)
            names.append(agency)
    except Exception as e:
        if not names:
            conn = get_connection()
            conn.execute("UPDATE reports SET notified = 0 WHERE id = ?", (report_id,))
            conn.commit()
            conn.close()
        log_step(report_id, "send agency alert", "notify_agency",
                 {"sent": bool(names), "agencies": names},
                 f"email failed: {type(e).__name__}")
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