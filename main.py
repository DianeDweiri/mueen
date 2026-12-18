import os
import secrets
import threading
import time
from collections import defaultdict
from typing import Literal, Optional

from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field

from schemas import ReportCreate
from database import init_db, get_connection, log_step, reset_cases
from agent import run_agent, fallback_to_operator, latest_free_id, mark_free_done
import approval
import email_tool
import followup
import places
import support
import tools
from chat import chat_safely

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

load_dotenv()
OPERATOR_KEYS = [k for k in (os.getenv("OPERATOR_KEY", ""), os.getenv("JUDGE_KEY", "")) if k]

app = FastAPI()
init_db()

app.mount("/static", StaticFiles(directory="static"), name="static")


class Answer(BaseModel):
    token: str
    yes: bool


class Message(BaseModel):
    token: str
    text: str = Field(min_length=1, max_length=500)


MAX_FREE_MESSAGES = 10
MESSAGE_GAP_SECONDS = 3


RUN_LOCK = threading.Lock()

_last_post = defaultdict(float)
RATE_SECONDS = float(os.getenv("RATE_LIMIT_SECONDS", "5"))


def rate_limit(request: Request):
    fwd = request.headers.get("x-forwarded-for", "")
    ip = fwd.split(",")[0].strip() or request.client.host
    now = time.time()
    if now - _last_post[ip] < RATE_SECONDS:
        raise HTTPException(status_code=429, detail="too many requests")
    _last_post[ip] = now


CACHE_TTL = 24 * 3600
CACHE_MAX = 500
_cache = {}
_cache_lock = threading.Lock()
_upstream_lock = threading.Lock()
_last_upstream = [0.0]


def cached_lookup(key, compute):
    now = time.time()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_TTL:
            return hit[1]
    with _upstream_lock:
        pause = 1.1 - (time.time() - _last_upstream[0])
        if pause > 0:
            time.sleep(pause)
        value = compute()
        _last_upstream[0] = time.time()
    if value:
        with _cache_lock:
            if len(_cache) >= CACHE_MAX:
                _cache.pop(next(iter(_cache)))
            _cache[key] = (time.time(), value)
    return value


def run_agent_safely(report_id):
    with RUN_LOCK:
        upto = latest_free_id(report_id)
        try:
            result = run_agent(report_id)
            if result and result.startswith("stopped"):
                fallback_to_operator(report_id)
        except Exception as e:
            log_step(report_id, "agent error", "none", {}, f"{type(e).__name__}: {str(e)[:200]}")
            fallback_to_operator(report_id)
        finally:
            pass


def load_report(report_id, token):
    conn = get_connection()
    r = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()
    if r is None or not r["token"] or not secrets.compare_digest(r["token"], token):
        raise HTTPException(status_code=404, detail="Report not found")
    return r


@app.get("/")
def reporter_page():
    return FileResponse("static/report.html")


START_TIME = time.time()


@app.get("/health")
def health():
    conn = get_connection()
    n = conn.execute("SELECT COUNT(*) AS n FROM reports").fetchone()["n"]
    conn.close()
    return {
        "reports": n,
        "uptime_seconds": int(time.time() - START_TIME),
    }


@app.get("/reverse")
def reverse(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180)):
    key = ("rev", round(lat, 4), round(lon, 4))
    return {"address": cached_lookup(key, lambda: tools.reverse_geocode(lat, lon))}


@app.get("/nearby")
def nearby(request: Request, lat: float, lon: float):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(status_code=422, detail="Bad coordinates")
    return places.nearby(lat, lon)


@app.get("/geocode")
def geocode(q: str = Query(min_length=3, max_length=120)):
    q = q.strip()
    return {"results": cached_lookup(("geo", q.lower()), lambda: tools.search_place(q))}


@app.get("/operator")
def operator_page():
    return FileResponse("static/operator.html")


@app.get("/live")
def live_page():
    return FileResponse("static/live.html")


@app.get("/judges")
def judges_page():
    return FileResponse("static/judges.html")


_idem = {}
_idem_lock = threading.Lock()


@app.post("/reports", status_code=201)
def create_report(report: ReportCreate, background: BackgroundTasks, request: Request,
                  x_request_id: str = Header(default="")):
    rid = x_request_id.strip()[:64]
    if rid:
        with _idem_lock:
            hit = _idem.get(rid)
        if hit:
            return hit
    rate_limit(request)
    if not (report.text or report.category):
        raise HTTPException(status_code=422, detail="Write a short text or choose a category")

    token = secrets.token_urlsafe(8)
    conn = get_connection()
    cur = conn.execute(
        """
        INSERT INTO reports
            (category, text, injuries, weapon, in_danger, latitude, longitude, location_source, token)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (report.category, report.text, report.injuries, report.weapon,
         report.in_danger, report.latitude, report.longitude, report.location_source, token),
    )
    conn.commit()
    report_id = cur.lastrowid
    conn.close()

    support.send_support(report_id, "received")
    support.send_support(report_id, "stay_safe")
    log_step(report_id, "acknowledge reporter", "message_support_send",
             {"sent": True, "kind": "received"}, "automatic acknowledgment sent by code on receipt")

    background.add_task(run_agent_safely, report_id)
    result = {"id": report_id, "token": token}
    if rid:
        with _idem_lock:
            if len(_idem) >= 1000:
                _idem.pop(next(iter(_idem)))
            _idem[rid] = result
    return result


@app.get("/reports/{report_id}/status")
def report_status(report_id: int, token: str):
    import silence
    silence.check()
    r = load_report(report_id, token)
    conn = get_connection()
    q = conn.execute(
        "SELECT question FROM questions WHERE report_id = ? AND answer IS NULL ORDER BY id DESC LIMIT 1",
        (report_id,),
    ).fetchone()
    msgs = conn.execute(
        "SELECT sender, text FROM messages WHERE report_id = ? ORDER BY id", (report_id,)
    ).fetchall()
    conn.close()

    if r["status"] == "closed":
        stage = "closed"
    elif r["status"] == "in_progress":
        stage = "agency_notified"
    elif q:
        stage = "needs_answer"
    elif approval.get_status(report_id, "notify_agency") == "pending":
        stage = "with_operator"
    else:
        stage = "processing"

    return {
        "id": report_id,
        "stage": stage,
        "severity": r["severity"],
        "open_question": q["question"] if q else None,
        "messages": [dict(m) for m in msgs],
    }


@app.post("/reports/{report_id}/answer")
def answer_question(report_id: int, body: Answer, background: BackgroundTasks):
    load_report(report_id, body.token)
    result = followup.answer(report_id, body.yes)
    if not result["ok"]:
        raise HTTPException(status_code=409, detail=result["reason"])
    background.add_task(run_agent_safely, report_id)
    return {"ok": True}


@app.post("/reports/{report_id}/message")
def reporter_message(report_id: int, body: Message, background: BackgroundTasks):
    r = load_report(report_id, body.token)
    if r["status"] == "closed":
        raise HTTPException(status_code=409, detail="Report is closed")
    text = body.text.strip()
    if not text:
        raise HTTPException(status_code=422, detail="Empty message")

    conn = get_connection()
    n = conn.execute(
        "SELECT COUNT(*) FROM messages WHERE report_id = ? AND kind IN ('free', 'free_done')",
        (report_id,),
    ).fetchone()[0]
    gap = conn.execute(
        "SELECT (julianday('now') - julianday(MAX(created_at))) * 86400 FROM messages "
        "WHERE report_id = ? AND sender = 'reporter'",
        (report_id,),
    ).fetchone()[0]
    if n >= MAX_FREE_MESSAGES or (gap is not None and gap < MESSAGE_GAP_SECONDS):
        conn.close()
        raise HTTPException(status_code=429, detail="Too many messages")
    cq = conn.execute(
        "UPDATE questions SET answer = -1, answered_at = CURRENT_TIMESTAMP "
        "WHERE report_id = ? AND answer IS NULL",
        (report_id,),
    )
    had_q = cq.rowcount > 0
    cm = conn.execute(
        "INSERT INTO messages (report_id, sender, text, kind) VALUES (?, 'reporter', ?, 'free')",
        (report_id, text),
    )
    msg_id = cm.lastrowid
    conn.commit()
    conn.close()
    log_step(report_id, "reporter message", "none", {"chars": len(text)},
             "free text from the reporter")
    background.add_task(chat_safely, report_id, msg_id)
    if had_q:
        background.add_task(run_agent_safely, report_id)
    return {"ok": True}


def require_operator(x_operator_key: str = Header(default="")):
    given = x_operator_key.encode()
    ok = False
    for k in OPERATOR_KEYS:
        if secrets.compare_digest(given, k.encode()):
            ok = True
    if not ok:
        raise HTTPException(status_code=401, detail="Operator key required")


SEV_RANK = "CASE severity WHEN 'حرجة' THEN 0 WHEN 'عالية' THEN 1 WHEN 'متوسطة' THEN 2 WHEN 'منخفضة' THEN 3 ELSE 4 END"


class Decision(BaseModel):
    approved: bool
    agencies: Optional[list[str]] = None


class UpdateDecision(BaseModel):
    approved: bool


class CaseEdit(BaseModel):
    summary: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[Literal["new", "in_progress", "closed"]] = None


@app.get("/operator/cases", dependencies=[Depends(require_operator)])
def operator_cases():
    import silence
    silence.check()
    conn = get_connection()
    rows = conn.execute(
        f"""
        SELECT id, created_at, status, severity, incident_type, agencies, summary, silent
        FROM reports
        ORDER BY (status = 'closed'), {SEV_RANK}, created_at
        """
    ).fetchall()
    conn.close()
    cases = []
    for r in rows:
        d = dict(r)
        d["approval"] = approval.get_status(r["id"], "notify_agency")
        d["update_approval"] = approval.get_status(r["id"], "notify_update")
        cases.append(d)
    return cases


@app.get("/operator/cases/{report_id}", dependencies=[Depends(require_operator)])
def operator_case(report_id: int):
    conn = get_connection()
    r = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    if r is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Report not found")
    data = dict(r)
    data.pop("token", None)
    data["messages"] = [
        dict(m) for m in conn.execute(
            "SELECT created_at, sender, text FROM messages WHERE report_id = ? ORDER BY id",
            (report_id,),
        )
    ]
    data["log"] = [
        dict(x) for x in conn.execute(
            "SELECT created_at, decision, tool, result, reasoning FROM activity_log WHERE report_id = ? ORDER BY id",
            (report_id,),
        )
    ]
    conn.close()
    data["approval"] = approval.get_status(report_id, "notify_agency")
    data["update_approval"] = approval.get_status(report_id, "notify_update")
    if data.get("latitude") is not None:
        try:
            lat, lon = data["latitude"], data["longitude"]
            data["nearby"] = cached_lookup(("near", round(lat, 3), round(lon, 3)),
                                           lambda: places.nearby(lat, lon))
        except Exception:
            data["nearby"] = None
    return data


@app.post("/operator/cases/{report_id}/decision", dependencies=[Depends(require_operator)])
def operator_decision(report_id: int, body: Decision):
    conn = get_connection()
    pending = conn.execute(
        """
        SELECT id FROM approvals
        WHERE report_id = ? AND action = 'notify_agency' AND status = 'pending'
        ORDER BY id DESC LIMIT 1
        """,
        (report_id,),
    ).fetchone()
    if pending is None:
        conn.close()
        raise HTTPException(status_code=409, detail="No pending approval for this case")

    if body.agencies is not None:
        bad = [a for a in body.agencies if a not in email_tool.AGENCY_ENV]
        if bad:
            conn.close()
            raise HTTPException(status_code=422, detail="Unknown agency")
        conn.execute(
            "UPDATE reports SET agencies = ? WHERE id = ?",
            (",".join(body.agencies), report_id),
        )
        conn.commit()
    conn.close()

    approval.decide(pending["id"], body.approved)
    if not body.approved:
        log_step(report_id, "operator decision", "notify_agency", {"sent": False}, "operator rejected")
        return {"sent": False, "status": "rejected"}
    return email_tool.notify_agency(report_id)


@app.post("/operator/cases/{report_id}/update-decision", dependencies=[Depends(require_operator)])
def operator_update_decision(report_id: int, body: UpdateDecision):
    conn = get_connection()
    pending = conn.execute(
        "SELECT id FROM approvals WHERE report_id = ? AND action = 'notify_update' "
        "AND status = 'pending' ORDER BY id DESC LIMIT 1",
        (report_id,),
    ).fetchone()
    conn.close()
    if pending is None:
        raise HTTPException(status_code=409, detail="No pending update approval")
    approval.decide(pending["id"], body.approved)
    if not body.approved:
        log_step(report_id, "operator decision", "notify_update", {"sent": False}, "operator rejected the update")
        return {"sent": False, "status": "rejected"}
    return email_tool.notify_update(report_id)


@app.post("/operator/cases/{report_id}/retry-send", dependencies=[Depends(require_operator)])
def operator_retry_send(report_id: int):
    return email_tool.notify_agency(report_id)


@app.post("/operator/reset", dependencies=[Depends(require_operator)])
def operator_reset():
    if os.getenv("ALLOW_RESET") != "1":
        raise HTTPException(status_code=403, detail="Reset is disabled")
    reset_cases()
    return {"ok": True}


@app.patch("/operator/cases/{report_id}", dependencies=[Depends(require_operator)])
def operator_edit(report_id: int, body: CaseEdit):
    conn = get_connection()
    r = conn.execute("SELECT id FROM reports WHERE id = ?", (report_id,)).fetchone()
    if r is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Report not found")
    if body.summary is not None:
        conn.execute("UPDATE reports SET summary = ? WHERE id = ?", (body.summary, report_id))
    if body.status is not None:
        conn.execute("UPDATE reports SET status = ? WHERE id = ?", (body.status, report_id))
    conn.commit()
    conn.close()
    log_step(report_id, "operator edit", "none",
             {"status": body.status, "summary_edited": body.summary is not None}, "edited by operator")
    if body.status == "closed":
        support.send_support(report_id, "closed")
    return {"ok": True}