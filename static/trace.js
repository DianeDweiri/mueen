const TOOL_AR = {
  incident_classify: "تصنيف الحالة",
  facility_nearest_find: "البحث عن أقرب وحدة",
  followup_ask: "سؤال للمبلّغ",
  notify_agency: "طلب موافقة المشغّل",
  message_support_send: "رسالة طمأنة ثابتة",
  update_case: "تحديث معلومة في البلاغ",
  chat_reply: "رد حر على المبلّغ",
  notify_update: "تحديث للجهة",
};
const SOURCE_AR = {
  agent: "قرار الوكيل",
  code: "قاعدة في الكود",
  operator: "المشغّل",
  fallback: "مسار احتياطي",
};
const SOURCE_ICON = { agent: "info", code: "check", operator: "check", fallback: "warn" };
// tools the agent chooses to call, but whose result comes from fixed code rules
const RESULT_BY_CODE = new Set([
  "incident_classify", "update_case", "followup_ask", "notify_agency", "facility_nearest_find",
]);
const REASON_AR = {
  "automatic acknowledgment sent by code on receipt": "أرسل الكود تأكيد الاستلام تلقائياً",
  "waiting for the operator": "بانتظار قرار المشغّل",
  "waiting for the reporter": "بانتظار جواب المبلّغ",
  "free text from the reporter": "رسالة حرة من المبلّغ",
  "edited by operator": "عدّل المشغّل الملخص",
  "operator approved": "وافق المشغّل",
  "operator rejected": "رفض المشغّل",
  "operator approved the update": "وافق المشغّل على التحديث",
  "operator rejected the update": "رفض المشغّل التحديث",
  "the guard rejected the agent's text": "الفلتر رفض نص الوكيل",
  "reached the step limit": "وصل الوكيل إلى حد الخطوات",
  "code check: the case file is not ready": "فحص الكود: ملف الحالة غير جاهز بعد",
  "code check: reconsider whether a question is needed": "فحص الكود: إعادة النظر في الحاجة لسؤال",
  "code check: a question may be needed before approval": "فحص الكود: قد يلزم سؤال قبل طلب الموافقة",
  "agent unavailable: the case was passed to the operator for manual review": "الوكيل غير متاح: حُوّلت الحالة إلى المشغّل للمراجعة اليدوية",
};
function reasonText(r) { return REASON_AR[r] || r; }

function tTime(utc) {
  const d = new Date(utc.replace(" ", "T") + "Z");
  return d.toLocaleTimeString("ar-JO", { timeZone: "Asia/Amman" });
}

function traceInfo(x) {
  const d = x.decision || "";
  const tool = x.tool || "none";
  if (d.startsWith("fallback")) return { label: "مسار احتياطي: الوكيل غير متاح", source: "fallback" };
  if (d === "send agency alert") return { label: "إرسال التنبيه إلى الجهة", source: "operator" };
  if (d === "send update alert") return { label: "إرسال التحديث إلى الجهة", source: "operator" };
  if (d.startsWith("operator")) return { label: "قرار المشغّل", source: "operator" };
  if (d === "reporter message") return { label: "رسالة جديدة من المبلّغ", source: "code" };
  if (d === "acknowledge reporter") return { label: "تأكيد استلام البلاغ", source: "code" };
  if (d.startsWith("chat reply blocked")) return { label: "الفلتر منع رداً غير آمن", source: "code" };
  if (d.includes("stop refused")) return { label: "الكود رفض الإيقاف: الملف غير جاهز", source: "code" };
  if (d.startsWith("notify held")) return { label: "الكود أوقف الإرسال لفحص سؤال", source: "code" };
  if (d === "paused") return { label: "إيقاف مؤقت بانتظار طرف", source: "code" };
  if (d.startsWith("agent error")) return { label: "خطأ في تشغيل الوكيل", source: "fallback" };
  if (/^step \d+: stop$/.test(d)) return { label: "الوكيل أنهى العمل بملخص", source: "agent" };
  if (d === "stopped") return { label: "توقف عند حد الخطوات", source: "fallback" };
  if (tool !== "none") return { label: TOOL_AR[tool] || tool, source: "agent", tool: tool };
  return { label: d, source: "code" };
}

// the source is always written as text (tag), never shown by color alone
function renderStep(x) {
  const info = traceInfo(x);
  const item = el("div", "trace-item " + info.source);
  const head = el("div", "trace-head");
  const tag = el("span", "trace-tag " + info.source);
  tag.append(icon(SOURCE_ICON[info.source]), document.createTextNode(" " + SOURCE_AR[info.source]));
  head.append(tag);
  head.append(el("strong", "", info.label));
  head.append(el("span", "trace-time", tTime(x.created_at)));
  item.append(head);
  if (x.reasoning) item.append(el("p", "trace-why", reasonText(x.reasoning)));
  if (info.tool && RESULT_BY_CODE.has(info.tool)) {
    item.append(el("p", "trace-note", "الوكيل اختار الأداة، والنتيجة من قواعد الكود"));
  }
  if (x.result && x.result !== "{}") {
    const det = document.createElement("details");
    det.append(el("summary", "", "النتيجة"));
    det.append(el("code", "", x.result));
    item.append(det);
  }
  return item;
}