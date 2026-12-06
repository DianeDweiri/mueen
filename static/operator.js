const KEY_NAME = "mueen_operator_key";
const SEV = { "حرجة": "crit", "عالية": "high", "متوسطة": "med", "منخفضة": "low" };
const STATUS = { new: "جديد", in_progress: "قيد التنفيذ", closed: "مغلق" };
const APPROVAL = { pending: "بانتظار موافقتك", approved: "تمت الموافقة", rejected: "مرفوض" };
const AGENCIES = ["الأمن العام", "الدفاع المدني", "الإسعاف"];

const gate = document.getElementById("gate");
const app = document.getElementById("app");
const stats = document.getElementById("stats");
const detailEmpty = document.getElementById("detail-empty");
const detailBody = document.getElementById("detail-body");
const list = document.getElementById("list");
const updated = document.getElementById("updated");
const keyInput = document.getElementById("key");
const gateMsg = document.getElementById("gate-msg");
let timer = null;
let openId = null;
let lastSig = "";
const RANK = { "حرجة": 0, "عالية": 1, "متوسطة": 2, "منخفضة": 3 };

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function when(utc) {
  const d = new Date(utc.replace(" ", "T") + "Z");
  return d.toLocaleString("ar-JO", { timeZone: "Asia/Amman", dateStyle: "short", timeStyle: "short" });
}

function yn(v) {
  if (v === null || v === undefined) return "غير معروف";
  return v ? "نعم" : "لا";
}

async function api(path, options = {}) {
  const r = await fetch(path, {
    ...options,
    headers: {
      "x-operator-key": sessionStorage.getItem(KEY_NAME) || "",
      "Content-Type": "application/json",
    },
  });
  if (r.status === 401) { logout("المفتاح غير صحيح"); throw new Error("401"); }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : String(r.status));
  return data;
}

function logout(message) {
  sessionStorage.removeItem(KEY_NAME);
  clearInterval(timer);
  openId = null;
  app.hidden = true;
  gate.hidden = false;
  document.title = "لوحة المشغّل · معين";
  gateMsg.textContent = message || "";
}

/* ---------- case list ---------- */

function card(c) {
  const a = el("article", "card clickable " + (SEV[c.severity] || ""));
  a.tabIndex = 0;
  if (c.id === openId) a.classList.add("active");
  a.setAttribute("role", "button");
  const head = el("div", "card-head");
  head.append(el("span", "id", "#" + c.id));
  head.append(el("span", "badge " + (SEV[c.severity] || ""), c.severity || "لم تُصنَّف"));
  if (APPROVAL[c.approval]) {
    head.append(el("span", "badge appr " + c.approval, APPROVAL[c.approval]));
  }
  a.append(head);

  const meta = el("div", "meta");
  meta.append(el("span", "", c.incident_type || "النوع غير محدد"));
  meta.append(el("span", "", c.agencies || "—"));
  meta.append(el("span", "", STATUS[c.status] || c.status));
  meta.append(el("span", "muted", when(c.created_at)));
  a.append(meta);

  if (c.summary) a.append(el("p", "summary", c.summary));
  a.addEventListener("click", () => openCase(c.id));
  a.addEventListener("keydown", (e) => { if (e.key === "Enter") openCase(c.id); });
  return a;
}

function sortCases(cases) {
  // pending approval first, then severity, then oldest first (longest waiting)
  return cases.slice().sort((x, y) =>
    (y.approval === "pending") - (x.approval === "pending") ||
    (x.status === "closed") - (y.status === "closed") ||
    (RANK[x.severity] ?? 4) - (RANK[y.severity] ?? 4) ||
    String(x.created_at).localeCompare(String(y.created_at)));
}

function renderStats(cases) {
  const open = cases.filter((c) => c.status !== "closed");
  const n = (f) => open.filter(f).length;
  const items = [
    ["pend", "بانتظار موافقتك", n((c) => c.approval === "pending")],
    ["crit", "حرجة", n((c) => c.severity === "حرجة")],
    ["high", "عالية", n((c) => c.severity === "عالية")],
    ["", "مفتوحة", open.length],
  ];
  stats.replaceChildren(...items.map(([cls, label, v]) => el("span", "stat " + cls, label + ": " + v)));
  const p = items[0][2];
  document.title = (p ? "(" + p + ") " : "") + "لوحة المشغّل · معين";
}

async function load() {
  try {
    const cases = sortCases(await api("/operator/cases"));
    list.replaceChildren(...cases.map(card));
    if (!cases.length) list.append(el("p", "muted", "لا توجد بلاغات بعد"));
    renderStats(cases);
    updated.textContent = "آخر تحديث: " +
      new Date().toLocaleTimeString("ar-JO", { timeZone: "Asia/Amman" });
    if (openId !== null) refreshOpen();
  } catch (e) {
    if (e.message !== "401") updated.textContent = "تعذّر الاتصال بالخادم، نعيد المحاولة";
  }
}

// re-render the open case only when something changed and the operator is not typing
async function refreshOpen() {
  const t = document.activeElement && document.activeElement.tagName;
  if (t === "TEXTAREA") return;
  try {
    const c = await api("/operator/cases/" + openId);
    const sig = [c.approval, c.status, c.messages.length, c.log.length].join("|");
    if (sig !== lastSig) paintDetail(c);
  } catch (e) { /* 401 handled in api() */ }
}

function showList() {
  openId = null;
  lastSig = "";
  detailBody.replaceChildren();
  detailEmpty.hidden = false;
  app.classList.remove("has-detail");
  app.hidden = false;
  load();
}

/* ---------- case detail ---------- */

function section(title) {
  const s = el("section", "box");
  s.append(el("h3", "", title));
  return s;
}

function row(label, value) {
  const r = el("div", "fact");
  r.append(el("span", "muted", label));
  r.append(el("span", "", value));
  return r;
}

function buildSummary(c) {
  const sum = section("ملخص الوكيل (يمكنك تعديله قبل الإرسال)");
  const ta = el("textarea");
  ta.rows = 5;
  ta.maxLength = 2000;
  ta.value = c.summary || "";
  sum.append(ta);
  const saveBtn = el("button", "secondary", "حفظ الملخص");
  const saveMsg = el("span", "muted");
  saveBtn.addEventListener("click", async () => {
    try {
      await api("/operator/cases/" + c.id, { method: "PATCH", body: JSON.stringify({ summary: ta.value }) });
      saveMsg.textContent = " تم الحفظ";
    } catch (e) { saveMsg.textContent = " تعذّر الحفظ"; }
  });
  sum.append(saveBtn, saveMsg);
  return { sum, ta };
}

function renderDetail(c) {
  const root = el("div");

  const head = el("div", "card-head big");
  head.append(el("h2", "", "بلاغ #" + c.id));
  head.append(el("span", "badge " + (SEV[c.severity] || ""), c.severity || "لم تُصنَّف"));
  if (APPROVAL[c.approval]) {
    head.append(el("span", "badge appr " + c.approval, APPROVAL[c.approval]));
  }
  root.append(head);

  const sumParts = buildSummary(c);
  root.append(renderDecision(c, sumParts.ta));

  const facts = section("الحقائق");
  const grid = el("div", "grid");
  grid.append(row("النوع", c.incident_type || "غير محدد"));
  grid.append(row("الجهات", c.agencies || "—"));
  grid.append(row("الحالة", STATUS[c.status] || c.status));
  grid.append(row("إصابات", yn(c.injuries)));
  grid.append(row("سلاح", yn(c.weapon)));
  grid.append(row("المبلّغ في خطر", yn(c.in_danger)));
  grid.append(row("الوقت", when(c.created_at)));
  const loc = el("div", "fact");
  loc.append(el("span", "muted", "الموقع"));
  if (c.latitude === null || c.latitude === undefined) {
    loc.append(el("span", "", "لم يشاركه المبلّغ"));
  } else {
    const link = el("a", "", c.latitude + ", " + c.longitude);
    link.href = "https://www.openstreetmap.org/?mlat=" + c.latitude + "&mlon=" + c.longitude +
      "#map=17/" + c.latitude + "/" + c.longitude;
    link.target = "_blank";
    link.rel = "noopener";
    loc.append(link);
  }
  grid.append(loc);
  facts.append(grid);
  root.append(facts);

  const text = section("نص البلاغ كما كتبه المبلّغ");
  text.append(el("blockquote", "", c.text || c.category || "—"));
  root.append(text);

  const chat = section("المحادثة مع المبلّغ");
  if (!c.messages.length) chat.append(el("p", "muted", "لا توجد رسائل"));
  c.messages.forEach((m) => {
    const line = el("div", "msg-line " + m.sender);
    line.append(el("strong", "", m.sender === "agent" ? "الوكيل: " : "المبلّغ: "));
    line.append(el("span", "", m.text));
    chat.append(line);
  });
  root.append(chat);

  root.append(sumParts.sum);

  const log = section("سجل نشاط الوكيل");
  c.log.forEach((x) => {
    const item = el("div", "log-item");
    item.append(el("span", "muted", when(x.created_at)));
    item.append(el("strong", "", x.tool === "none" ? x.decision : x.tool));
    if (x.reasoning) item.append(el("p", "", x.reasoning));
    if (x.result && x.result !== "{}") item.append(el("code", "", x.result.slice(0, 220)));
    log.append(item);
  });
  root.append(log);

  return root;
}

function renderDecision(c, summaryBox) {
  const box = section("قرار الإرسال إلى الجهة");
  box.classList.add("decision");

  if (c.approval === "approved") {
    if (c.status === "new") {
      box.append(el("p", "msg", "تمت الموافقة لكن التنبيه لم يُرسل. راجعي سجل النشاط."));
    } else {
      box.append(el("p", "ok", "تمت الموافقة وأُرسل التنبيه إلى: " + (c.agencies || "—")));
    }
  } else if (c.approval === "rejected") {
    box.append(el("p", "muted", "رُفض الإرسال ولم يُرسل أي تنبيه."));
  } else if (c.approval !== "pending") {
    const last = c.messages[c.messages.length - 1];
    const waitingReporter = last && last.sender === "agent";
    box.append(el("p", "muted", waitingReporter
      ? "بانتظار جواب المبلّغ على سؤال الوكيل."
      : "الوكيل لم يطلب موافقة بعد."));
  } else {
    box.append(el("p", "", "اختاري الجهة أو الجهات التي سيصلها التنبيه، ثم قرّري. لن يُرسل شيء قبل موافقتك."));
    const chosen = (c.agencies || "").split(",");
    const checks = AGENCIES.map((name) => {
      const label = el("label", "check");
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.value = name;
      cb.checked = chosen.includes(name);
      label.append(cb, document.createTextNode(" " + name));
      box.append(label);
      return cb;
    });
    const msg = el("p", "msg");
    const approve = el("button", "", "موافقة وإرسال التنبيه");
    const reject = el("button", "danger", "رفض");

    async function decide(approved) {
      const agencies = checks.filter((x) => x.checked).map((x) => x.value);
      if (approved && !agencies.length) { msg.textContent = "اختاري جهة واحدة على الأقل"; return; }
      const question = approved
        ? "سيُرسل تنبيه حقيقي (تجريبي) إلى: " + agencies.join("، ") + ". هل أنتِ متأكدة؟"
        : "هل تريدين رفض إرسال هذا البلاغ؟";
      if (!window.confirm(question)) return;
      try {
        await api("/operator/cases/" + c.id, { method: "PATCH", body: JSON.stringify({ summary: summaryBox.value }) });
        await api("/operator/cases/" + c.id + "/decision", {
          method: "POST",
          body: JSON.stringify({ approved, agencies: approved ? agencies : null }),
        });
        openCase(c.id);
      } catch (e) {
        if (e.message !== "401") msg.textContent = "تعذّر تنفيذ القرار: " + e.message;
      }
    }
    approve.addEventListener("click", () => decide(true));
    reject.addEventListener("click", () => decide(false));
    box.append(approve, reject, msg);
  }

  if (c.status !== "closed") {
    const close = el("button", "secondary", "إغلاق البلاغ");
    close.addEventListener("click", async () => {
      if (!window.confirm("هل تريدين إغلاق هذا البلاغ؟")) return;
      try {
        await api("/operator/cases/" + c.id, { method: "PATCH", body: JSON.stringify({ status: "closed" }) });
        openCase(c.id);
      } catch (e) { /* the 401 case is handled in api() */ }
    });
    box.append(close);
  }
  return box;
}

function paintDetail(c) {
  lastSig = [c.approval, c.status, c.messages.length, c.log.length].join("|");
  detailEmpty.hidden = true;
  detailBody.replaceChildren(renderDetail(c));
}

async function openCase(id) {
  try {
    const c = await api("/operator/cases/" + id);
    openId = id;
    app.classList.add("has-detail");
    paintDetail(c);
    list.querySelectorAll(".card").forEach((x) =>
      x.classList.toggle("active", x.querySelector(".id").textContent === "#" + id));
    window.scrollTo(0, 0);
  } catch (e) {
    if (e.message !== "401") updated.textContent = "تعذّر فتح البلاغ";
  }
}

/* ---------- start ---------- */

function start() {
  gate.hidden = true;
  showList();
  clearInterval(timer);
  timer = setInterval(load, 4000);
}

function submitKey() {
  gateMsg.textContent = "جارٍ التحقق…";
  sessionStorage.setItem(KEY_NAME, keyInput.value.trim());
  keyInput.value = "";
  try {
    start();
  } catch (e) {
    gateMsg.textContent = "خطأ في الصفحة: " + e.message;
  }
}

document.getElementById("enter").addEventListener("click", submitKey);
keyInput.addEventListener("keydown", (e) => { if (e.key === "Enter") submitKey(); });
document.getElementById("back").addEventListener("click", showList);

if (sessionStorage.getItem(KEY_NAME)) start();