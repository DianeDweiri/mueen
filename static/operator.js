const KEY_NAME = "mueen_operator_key";
const SEV = { "حرجة": "crit", "عالية": "high", "متوسطة": "med", "منخفضة": "low" };
const SEV_ICON = { crit: "warn", high: "warn", med: "info", low: "check" };
const STATUS = { new: "جديد", in_progress: "قيد التنفيذ", closed: "مغلق" };
const APPROVAL = { pending: "بانتظار الموافقة", approved: "تمت الموافقة", rejected: "مرفوض" };
const APPROVAL_ICON = { pending: "clock", approved: "check", rejected: "x" };
const AGENCIES = ["الأمن العام", "الدفاع المدني", "الإسعاف"];
const RANK = { "حرجة": 0, "عالية": 1, "متوسطة": 2, "منخفضة": 3 };

const gate = $("gate");
const app = $("app");
const stats = $("stats");
const detailEmpty = $("detail-empty");
const detailBody = $("detail-body");
const list = $("list");
const updated = $("updated");
const keyInput = $("key");
const gateMsg = $("gate-msg");
const logoutBtn = $("logout");
let timer = null;
let openId = null;
let lastSig = "";
let listSig = "";
let lastPending = -1;

// a judge key saved by /judges is used for this session
try {
  const jk = localStorage.getItem("mueen_judge_key");
  if (jk && !sessionStorage.getItem(KEY_NAME)) sessionStorage.setItem(KEY_NAME, jk);
} catch (e) { /* storage blocked */ }

function when(utc) {
  const d = new Date(utc.replace(" ", "T") + "Z");
  return d.toLocaleString("ar-JO", { timeZone: "Asia/Amman", dateStyle: "short", timeStyle: "short" });
}
function yn(v) {
  if (v === null || v === undefined) return "غير معروف";
  return v ? "نعم" : "لا";
}
const needs = (c) => c.approval === "pending" || c.update_approval === "pending";
const handled = (c) => c.status === "closed" ||
  ((c.approval === "approved" || c.approval === "rejected") && c.update_approval !== "pending");
let filterMode = "open";
let searchId = "";
const visible = (c) => {
  if (searchId) return String(c.id).includes(searchId);
  if (filterMode === "open") return !handled(c);
  if (filterMode === "done") return handled(c);
  return true;
};
const detailSig = (c) =>
  [c.approval, c.update_approval, c.severity, c.status, c.silent, c.messages.length, c.log.length].join("|");

async function api(path, options = {}) {
  const r = await fetch(path, {
    ...options,
    headers: { "x-operator-key": sessionStorage.getItem(KEY_NAME) || "", "Content-Type": "application/json" },
  });
  if (r.status === 401) { logout("المفتاح غير صحيح"); throw new Error("401"); }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : String(r.status));
  return data;
}

function logout(message) {
  sessionStorage.removeItem(KEY_NAME);
  try { localStorage.removeItem("mueen_judge_key"); } catch (e) { /* ignore */ }
  clearInterval(timer);
  openId = null;
  app.hidden = true;
  logoutBtn.hidden = true;
  gate.hidden = false;
  document.title = "لوحة المشغّل · معين";
  gateMsg.textContent = message || "";
}

function sevBadge(severity) {
  const k = SEV[severity];
  const b = el("span", "badge " + (k || "none"));
  b.append(icon(SEV_ICON[k] || "info"), document.createTextNode(severity || "لم تُصنَّف"));
  return b;
}
function apprBadge(state, text) {
  const b = el("span", "badge appr " + state);
  b.append(icon(APPROVAL_ICON[state]), document.createTextNode(text || APPROVAL[state]));
  return b;
}

/* ---------- case list ---------- */

function card(c) {
  const li = el("li");
  const a = el("button", "card " + (SEV[c.severity] || ""));
  a.type = "button";
  a.dataset.id = c.id;
  if (c.id === openId) { a.classList.add("active"); a.setAttribute("aria-current", "true"); }
  const head = el("div", "card-head");
  head.append(el("span", "id", "#" + c.id), sevBadge(c.severity));
  if (APPROVAL[c.approval]) head.append(apprBadge(c.approval));
  if (c.silent) head.append(el("span", "badge crit", "لم يرد المبلّغ"));
  if (c.update_approval === "pending") head.append(apprBadge("pending", "تحديث بانتظار الموافقة"));
  a.append(head);
  const meta = el("div", "meta");
  meta.append(el("span", "", c.incident_type || "النوع غير محدد"));
  meta.append(el("span", "", agList(c)));
  meta.append(el("span", "", STATUS[c.status] || c.status));
  meta.append(el("span", "", when(c.created_at)));
  a.append(meta);
  if (c.summary) a.append(el("p", "summary", c.summary));
  a.addEventListener("click", () => openCase(c.id));
  li.append(a);
  return li;
}

function sortCases(cases) {
  // waiting for approval first, then open before closed, then severity, then oldest first
  return cases.slice().sort((x, y) =>
    needs(y) - needs(x) ||
    handled(x) - handled(y) ||
    (RANK[x.severity] ?? 4) - (RANK[y.severity] ?? 4) ||
    String(x.created_at).localeCompare(String(y.created_at)));
}

function renderStats(cases) {
  const open = cases.filter((c) => !handled(c));
  const n = (f) => open.filter(f).length;
  const items = [
    ["pend", "بانتظار الموافقة", n(needs), "clock"],
    ["", "حرجة", n((c) => c.severity === "حرجة"), "warn"],
    ["", "عالية", n((c) => c.severity === "عالية"), "warn"],
    ["", "بحاجة لقرار", open.length, "info"],
  ];
  stats.replaceChildren(...items.map(([cls, label, v, ic]) => {
    const s = el("span", "stat " + cls);
    s.append(icon(ic), document.createTextNode(label + ": " + v));
    return s;
  }));
  const p = items[0][2];
  document.title = (p ? "(" + p + ") " : "") + "لوحة المشغّل · معين";
  if (lastPending !== -1 && p > lastPending) announce("بلاغ جديد بانتظار الموافقة. العدد الآن " + p);
  lastPending = p;
}

let pressing = false;
const releasePress = () => { setTimeout(() => { pressing = false; }, 250); };
document.addEventListener("pointerdown", () => { pressing = true; }, true);
document.addEventListener("pointerup", releasePress, true);
document.addEventListener("pointercancel", releasePress, true);

async function load() {
  try {
    const all = sortCases(await api("/operator/cases"));
    const cases = all.filter(visible);
    const sig = cases.map((c) => [c.id, c.severity, c.approval, c.update_approval, c.status, c.silent, c.summary].join("~")).join("|")
      + "|" + openId + "|" + filterMode + "|" + searchId;
    if (sig !== listSig && !pressing) {
      listSig = sig;
      const focusId = document.activeElement && document.activeElement.dataset && document.activeElement.dataset.id;
      list.replaceChildren(...cases.map(card));
      if (!cases.length) list.append(el("li", "muted", searchId ? "لا يوجد بلاغ بهذا الرقم" : "لا توجد بلاغات في هذا القسم"));
      if (focusId) { const f = list.querySelector('[data-id="' + focusId + '"]'); if (f) f.focus(); }
    }
    renderStats(all);
    updated.textContent = "آخر تحديث: " + new Date().toLocaleTimeString("ar-JO", { timeZone: "Asia/Amman" });
    if (openId !== null) refreshOpen();
  } catch (e) {
    if (e.message !== "401") updated.textContent = "تعذّر الاتصال بالخادم، تُعاد المحاولة";
  }
}

// re-render the open case only when something changed and the operator is not typing
async function refreshOpen() {
  const t = document.activeElement && document.activeElement.tagName;
  if (t === "TEXTAREA" || pressing) return;
  try {
    const c = await api("/operator/cases/" + openId);
    if (detailSig(c) !== lastSig) paintDetail(c);
  } catch (e) { /* 401 handled in api() */ }
}

function showList() {
  const prev = openId;
  openId = null;
  lastSig = "";
  listSig = "";
  detailBody.replaceChildren();
  detailEmpty.hidden = false;
  app.classList.remove("has-detail");
  app.hidden = false;
  load().then(() => {
    const f = prev !== null && list.querySelector('[data-id="' + prev + '"]');
    if (f) f.focus();
  });
}

/* ---------- case detail ---------- */

function section(title, level) {
  const s = el("section", "box");
  s.append(el(level || "h3", "", title));
  return s;
}
function row(label, value) {
  const r = el("div", "fact");
  r.append(el("dt", "", label));
  r.append(el("dd", "", value));
  return r;
}

function buildSummary(c) {
  const sum = section("ملخص الوكيل (قابل للتعديل قبل الإرسال)");
  const lab = el("label", "sr-only", "ملخص الوكيل");
  const ta = el("textarea");
  ta.id = "summary-box";
  lab.htmlFor = ta.id;
  ta.rows = 5;
  ta.maxLength = 2000;
  ta.value = c.summary || "";
  sum.append(lab, ta);
  const saveBtn = el("button", "btn ghost", "حفظ الملخص");
  saveBtn.type = "button";
  const saveMsg = el("span", "muted", "");
  saveMsg.setAttribute("role", "status");
  saveBtn.addEventListener("click", async () => {
    try {
      await api("/operator/cases/" + c.id, { method: "PATCH", body: JSON.stringify({ summary: ta.value }) });
      saveMsg.textContent = "تم الحفظ";
    } catch (e) { saveMsg.textContent = "تعذّر الحفظ"; }
  });
  const r = el("div", "row");
  r.append(saveBtn, saveMsg);
  sum.append(r);
  return { sum, ta };
}

function renderDetail(c) {
  const root = el("div");
  const head = el("div", "card-head big");
  const h = el("h2", "", "بلاغ #" + c.id);
  h.tabIndex = -1;
  h.id = "detail-h";
  head.append(h, sevBadge(c.severity));
  if (APPROVAL[c.approval]) head.append(apprBadge(c.approval));
  if (c.silent) head.append(el("span", "badge crit", "لم يرد المبلّغ"));
  root.append(head);

  const sumParts = buildSummary(c);
  if (c.update_approval === "pending") root.append(renderUpdateDecision(c));
  root.append(renderDecision(c, sumParts.ta));

  const facts = section("الحقائق");
  const grid = el("dl", "grid");
  grid.append(row("النوع", c.incident_type || "غير محدد"));
  grid.append(row("الجهات", agList(c)));
  grid.append(row("الحالة", STATUS[c.status] || c.status));
  grid.append(row("إصابات", yn(c.injuries)));
  grid.append(row("سلاح", yn(c.weapon)));
  grid.append(row("المبلّغ في خطر", yn(c.in_danger)));
  grid.append(row("الوقت", when(c.created_at)));
  grid.append(row("الموقع", c.latitude === null || c.latitude === undefined ? "لم يشاركه المبلّغ" : "على الخريطة أدناه"));
  const nb = c.nearby || {};
  const nbText = (x) => x ? x.name + " (حوالي " + x.distance_km + " كم)" : "غير متاح";
  if (c.latitude !== null && c.latitude !== undefined) {
    grid.append(row("أقرب مستشفى", nbText(nb.hospital)));
    grid.append(row("أقرب مركز أمني", nbText(nb.police)));
    if (nb.fire_station) grid.append(row("أقرب مركز دفاع مدني", nbText(nb.fire_station)));
  }
  facts.append(grid);
  root.append(facts);

  if (c.latitude !== null && c.latitude !== undefined) {
    const mapSec = section("موقع البلاغ");
    const mapDiv = el("div", "map-box");
    const coords = el("p", "small muted");
    const bd = document.createElement("bdi");
    bd.dir = "ltr";
    bd.textContent = c.latitude + ", " + c.longitude;
    coords.append("الإحداثيات: ", bd);
    mapSec.append(coords, mapDiv);
    const link = el("a", "", "فتح الموقع في الخرائط");
    link.href = "https://www.google.com/maps?q=" + c.latitude + "," + c.longitude;
    link.target = "_blank";
    link.rel = "noopener";
    mapSec.append(link);
    root.append(mapSec);
    setTimeout(() => addNearby(showMap(mapDiv, c.latitude, c.longitude), c), 0);
  }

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

  const log = section("قرارات الوكيل خطوة بخطوة");
  c.log.forEach((x) => log.append(renderStep(x)));
  root.append(log);
  return root;
}

function renderUpdateDecision(c) {
  const box = section("تحديث على بلاغ أُرسل سابقاً");
  box.classList.add("decision");
  box.append(el("p", "",
    "ارتفعت الخطورة بعد إرسال التنبيه الأول (الآن: " + (c.severity || "—") +
    "). هل يُرسل تحديث إلى: " + agList(c) + "؟"));
  const msg = el("p", "msg");
  msg.setAttribute("role", "alert");
  const approve = el("button", "btn", "موافقة وإرسال التحديث");
  const reject = el("button", "btn danger", "رفض");
  approve.type = reject.type = "button";
  async function decide(approved) {
    const q = approved
      ? "سيُرسل تحديث تجريبي إلى: " + agList(c) + ". تأكيد الإرسال؟"
      : "تأكيد رفض إرسال التحديث؟";
    if (!window.confirm(q)) return;
    try {
      await api("/operator/cases/" + c.id + "/update-decision", { method: "POST", body: JSON.stringify({ approved }) });
      announce(approved ? "تم إرسال التحديث" : "تم رفض التحديث");
      openCase(c.id);
    } catch (e) {
      if (e.message !== "401") msg.textContent = "تعذّر تنفيذ القرار: " + e.message;
    }
  }
  approve.addEventListener("click", () => decide(true));
  reject.addEventListener("click", () => decide(false));
  const r = el("div", "row");
  r.append(approve, reject);
  box.append(r, msg);
  return box;
}

function renderDecision(c, summaryBox) {
  const box = section("قرار الإرسال إلى الجهة");
  box.classList.add("decision");

  if (c.approval === "approved") {
    if (c.status === "new") {
      const m = el("p", "msg");
      m.append(icon("warn"), document.createTextNode("تمت الموافقة لكن التنبيه لم يُرسل. يُراجع سجل القرارات أدناه."));
      box.append(m);
      const retry = el("button", "btn", "إعادة محاولة الإرسال");
      retry.type = "button";
      const rmsg = el("p", "msg");
      rmsg.setAttribute("role", "alert");
      retry.addEventListener("click", async () => {
        retry.disabled = true;
        try {
          const res = await api("/operator/cases/" + c.id + "/retry-send", { method: "POST", body: "{}" });
          if (res.sent) { openCase(c.id); return; }
          rmsg.textContent = "لم يُرسل: " + (res.reason || "");
        } catch (e) {
          if (e.message !== "401") rmsg.textContent = "تعذّر الاتصال";
        }
        retry.disabled = false;
      });
      box.append(retry, rmsg);
    } else {
      const p = el("p", "ok");
      p.append(icon("check"), document.createTextNode(" تمت الموافقة وأُرسل التنبيه إلى: " + agList(c)));
      box.append(p);
    }
  } else if (c.approval === "rejected") {
    box.append(el("p", "muted", "رُفض الإرسال ولم يُرسل أي تنبيه."));
  } else if (c.approval !== "pending") {
    const last = c.messages[c.messages.length - 1];
    box.append(el("p", "muted", last && last.sender === "agent"
      ? "بانتظار جواب المبلّغ على سؤال الوكيل."
      : "الوكيل لم يطلب موافقة بعد."));
  } else {
    box.append(el("p", "", "تُحدَّد الجهة أو الجهات التي سيصلها التنبيه ثم يُتخذ القرار. لن يُرسل شيء قبل الموافقة."));
    const chosen = (c.agencies || "").split(",");
    const fs = el("fieldset", "agencies");
    fs.append(el("legend", "", "الجهات"));
    const checks = AGENCIES.map((name) => {
      const label = el("label", "check");
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.value = name;
      cb.checked = chosen.includes(name);
      label.append(cb, document.createTextNode(name));
      fs.append(label);
      return cb;
    });
    box.append(fs);
    const msg = el("p", "msg");
    msg.setAttribute("role", "alert");
    const approve = el("button", "btn", "موافقة وإرسال التنبيه");
    const reject = el("button", "btn danger", "رفض");
    approve.type = reject.type = "button";

    async function decide(approved) {
      const agencies = checks.filter((x) => x.checked).map((x) => x.value);
      if (approved && !agencies.length) { msg.textContent = "يلزم اختيار جهة واحدة على الأقل"; return; }
      const question = approved
        ? "سيُرسل تنبيه (تجريبي) إلى: " + agencies.join("، ") + ". تأكيد الإرسال؟"
        : "تأكيد رفض إرسال هذا البلاغ؟";
      if (!window.confirm(question)) return;
      try {
        await api("/operator/cases/" + c.id, { method: "PATCH", body: JSON.stringify({ summary: summaryBox.value }) });
        await api("/operator/cases/" + c.id + "/decision", {
          method: "POST", body: JSON.stringify({ approved, agencies: approved ? agencies : null }),
        });
        announce(approved ? "تمت الموافقة وأُرسل التنبيه" : "تم رفض الإرسال");
        openCase(c.id);
      } catch (e) {
        if (e.message !== "401") msg.textContent = "تعذّر تنفيذ القرار: " + e.message;
      }
    }
    approve.addEventListener("click", () => decide(true));
    reject.addEventListener("click", () => decide(false));
    const r = el("div", "row");
    r.append(approve, reject);
    box.append(r, msg);
  }

  if (c.status !== "closed") {
    const close = el("button", "btn ghost", "إغلاق البلاغ");
    close.type = "button";
    close.addEventListener("click", async () => {
      if (!window.confirm("تأكيد إغلاق هذا البلاغ؟")) return;
      try {
        await api("/operator/cases/" + c.id, { method: "PATCH", body: JSON.stringify({ status: "closed" }) });
        announce("تم إغلاق البلاغ");
        openCase(c.id);
      } catch (e) { /* the 401 case is handled in api() */ }
    });
    const r = el("div", "row");
    r.append(close);
    box.append(r);
  }
  return box;
}

function paintDetail(c) {
  lastSig = detailSig(c);
  detailEmpty.hidden = true;
  detailBody.replaceChildren(renderDetail(c));
}

async function openCase(id) {
  try {
    const c = await api("/operator/cases/" + id);
    const first = openId !== id;
    openId = id;
    listSig = "";
    app.classList.add("has-detail");
    paintDetail(c);
    list.querySelectorAll(".card").forEach((x) => {
      const on = x.dataset.id === String(id);
      x.classList.toggle("active", on);
      if (on) x.setAttribute("aria-current", "true"); else x.removeAttribute("aria-current");
    });
    if (first) {
      window.scrollTo(0, 0);
      const h = $("detail-h");
      if (h) h.focus();
    }
  } catch (e) {
    if (e.message !== "401") updated.textContent = "تعذّر فتح البلاغ";
  }
}

/* ---------- start ---------- */

function start() {
  gate.hidden = true;
  logoutBtn.hidden = false;
  showList();
  clearInterval(timer);
  timer = setInterval(load, 4000);
}
function submitKey() {
  const v = keyInput.value.trim();
  if (!v) { gateMsg.textContent = "يلزم إدخال المفتاح"; return; }
  gateMsg.textContent = "";
  sessionStorage.setItem(KEY_NAME, v);
  keyInput.value = "";
  start();
}

$("enter").addEventListener("click", submitKey);
keyInput.addEventListener("keydown", (e) => { if (e.key === "Enter") submitKey(); });
$("back").addEventListener("click", showList);
logoutBtn.addEventListener("click", () => logout("تم الخروج"));
$("find").addEventListener("input", (e) => {
  searchId = e.target.value.replace(/\D/g, "");
  listSig = "";
  load();
});
document.querySelectorAll("#filters button").forEach((b) => {
  b.addEventListener("click", () => {
    filterMode = b.dataset.f;
    document.querySelectorAll("#filters button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    listSig = "";
    load();
  });
});
if (sessionStorage.getItem(KEY_NAME)) start();