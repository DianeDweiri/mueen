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
// tools the agent chooses to call, but whose result comes from fixed code rules
const RESULT_BY_CODE = new Set([
  "incident_classify", "update_case", "followup_ask", "notify_agency", "facility_nearest_find",
]);

function tEl(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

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

function renderStep(x) {
  const info = traceInfo(x);
  const item = tEl("div", "trace-item " + info.source);
  const head = tEl("div", "trace-head");
  head.append(tEl("span", "trace-tag " + info.source, SOURCE_AR[info.source]));
  head.append(tEl("strong", "", info.label));
  head.append(tEl("span", "muted trace-time", tTime(x.created_at)));
  item.append(head);
  if (x.reasoning) item.append(tEl("p", "trace-why", x.reasoning));
  if (info.tool && RESULT_BY_CODE.has(info.tool)) {
    item.append(tEl("p", "trace-note", "الوكيل اختار الأداة، والنتيجة من قواعد الكود"));
  }
  if (x.result && x.result !== "{}") {
    const det = document.createElement("details");
    det.append(tEl("summary", "", "النتيجة"));
    det.append(tEl("code", "", x.result));
    item.append(det);
  }
  return item;
}