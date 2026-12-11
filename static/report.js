const $ = (id) => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
const STORE = "mueen_report";

const CATS = [
  { value: "حريق", label: "حريق", icon: "fire" },
  { value: "طبي", label: "حالة طبية", icon: "medical" },
  { value: "حادث سير", label: "حادث سير", icon: "car" },
  { value: "جريمة قتل", label: "جريمة قتل", icon: "murder" },
  { value: "تحرش", label: "تحرش", icon: "harass" },
  { value: "تهديد", label: "تهديد", icon: "threat" },
  { value: "سرقة/اقتحام", label: "سرقة أو اقتحام", icon: "door" },
  { value: "مشاجرة", label: "مشاجرة", icon: "fight" },
  { value: "تعاطي مخدرات", label: "مخدرات", icon: "pill" },
  { value: "أخرى", label: "أخرى", icon: "dots" },
];
const STAGES = {
  processing: { text: "نراجع حالتك الآن", done: 1 },
  needs_answer: { text: "عندنا سؤال قصير، ويمكنك تخطيه", done: 1 },
  with_operator: { text: "المشغّل يراجع بلاغك الآن", done: 2 },
  agency_notified: { text: "تم إبلاغ الجهة المختصة", done: 4 },
  closed: { text: "أُغلق البلاغ", done: 4 },
};
const STEP_NAMES = ["استلام البلاغ", "مراجعة الحالة", "مراجعة المشغّل", "إبلاغ الجهة"];

const LEVEL = {
  "حرجة": { rank: 3, icon: "warn", text: "تقدير الحالة: أولوية قصوى، نتابعها بأسرع ما يمكن" },
  "عالية": { rank: 2, icon: "warn", text: "تقدير الحالة: أولوية عالية" },
  "متوسطة": { rank: 1, icon: "info", text: "تقدير الحالة: أولوية متوسطة" },
  "منخفضة": { rank: 0, icon: "check", text: "تقدير الحالة: أولوية عادية" },
};
let lastSeverity = null;

const ICONS = {
  fire: '<path d="M12 3c.8 3-2.5 4.5-2.5 8a2.5 2.5 0 0 0 5 0c0-.9-.3-1.6-.7-2.3C16.8 10 19 12.2 19 15.2A7 7 0 0 1 5 15.2C5 10.5 9.5 7.8 12 3z"/>',
  medical: '<circle cx="12" cy="12" r="9"/><path d="M12 7.5v9M7.5 12h9"/>',
  car: '<path d="M4 15.5V12l2-4.5h12L20 12v3.5M4 15.5h16M4 15.5V18M20 15.5V18"/><circle cx="8" cy="13" r=".6"/><circle cx="16" cy="13" r=".6"/>',
  threat: '<path d="M12 3l7.5 3v5.5c0 4.6-3.2 7.9-7.5 9.5-4.3-1.6-7.5-4.9-7.5-9.5V6z"/><path d="M12 8v4.5M12 15.5v.01"/>',
  door: '<path d="M6 21V4.5L16 3v18M3 21h18"/><circle cx="13" cy="12.5" r=".7"/>',
  fight: '<path d="M5 5l14 14M19 5L5 19"/>',
  pill: '<g transform="rotate(-45 12 12)"><rect x="3" y="8" width="18" height="8" rx="4"/><path d="M12 8v8"/></g>',
  murder: '<path d="M20 4l-9 4 5 5z"/><path d="M10 9l5 5"/><path d="M12.5 11.5L5 19"/><circle cx="4.5" cy="19.5" r="1"/>',
  harass: '<path d="M8 12V6a1.2 1.2 0 0 1 2.4 0v4M10.4 10V4.5a1.2 1.2 0 0 1 2.4 0V10M12.8 10V5.5a1.2 1.2 0 0 1 2.4 0V12M15.2 8.5a1.2 1.2 0 0 1 2.4 0V14a6 6 0 0 1-6 6h-.5a5 5 0 0 1-4-2L5 14.5a1.2 1.2 0 0 1 2-1.3L8 14.5"/>',
  dots: '<circle cx="6" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="18" cy="12" r="1.3"/>',
  moon: '<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>',
  speaker: '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z"/><path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>',
  warn: '<path d="M12 3.5l9.5 16.5h-19z"/><path d="M12 10v4.5M12 17v.01"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
};

function icon(name, cls) {
  const s = document.createElementNS(NS, "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  s.setAttribute("aria-hidden", "true");
  s.setAttribute("class", "ic" + (cls ? " " + cls : ""));
  s.innerHTML = ICONS[name] || "";
  return s;
}

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

document.querySelectorAll("[data-icon]").forEach((e) => e.prepend(icon(e.dataset.icon)));

/* ---------- announcements and optional voice ---------- */

const sr = $("sr");
function announce(text) {
  sr.textContent = "";
  setTimeout(() => { sr.textContent = text; }, 60);
}

let voiceOn = false;
function say(text) {
  if (!voiceOn || !("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "ar";
    window.speechSynthesis.speak(u);
  } catch (e) { /* voice is optional */ }
}
function tell(text) { announce(text); say(text); }

function buzz() {
  try { if (navigator.vibrate) navigator.vibrate(40); } catch (e) { /* optional */ }
}

const voiceBtn = $("voice-btn");
if (!("speechSynthesis" in window)) voiceBtn.hidden = true;
voiceBtn.addEventListener("click", () => {
  voiceOn = !voiceOn;
  voiceBtn.setAttribute("aria-pressed", String(voiceOn));
  if (voiceOn) {
    say("تم تفعيل الإرشاد الصوتي. يمكن اختيار نوع الحالة، ثم التأكد من الموقع، ثم إرسال البلاغ.");
    announce("تم تفعيل الإرشاد الصوتي");
  } else {
    try { window.speechSynthesis.cancel(); } catch (e) { /* ignore */ }
    announce("تم إيقاف الإرشاد الصوتي");
  }
});

/* ---------- theme ---------- */

function currentTheme() {
  const t = document.documentElement.getAttribute("data-theme");
  if (t) return t;
  return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}
function paintThemeButton() {
  const dark = currentTheme() === "dark";
  $("theme-icon").replaceChildren(icon(dark ? "sun" : "moon"));
  $("theme-btn").setAttribute("aria-label", dark ? "المظهر الحالي داكن. التبديل إلى الفاتح" : "المظهر الحالي فاتح. التبديل إلى الداكن");
}
$("theme-btn").addEventListener("click", () => {
  const next = currentTheme() === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  try { localStorage.setItem("mueen_theme", next); } catch (e) { /* optional */ }
  paintThemeButton();
  announce(next === "dark" ? "تم تفعيل المظهر الداكن" : "تم تفعيل المظهر الفاتح");
});
paintThemeButton();

/* ---------- category choice ---------- */

function radioGroup(container, items, onChange) {
  let value = null;
  const buttons = items.map((it) => {
    const b = el("button", "opt");
    b.type = "button";
    b.setAttribute("role", "radio");
    b.setAttribute("aria-checked", "false");
    b.tabIndex = -1;
    if (it.icon) b.append(icon(it.icon, "cat"));
    b.append(el("span", "lab", it.label));
    b.append(icon("check", "check"));
    container.append(b);
    return b;
  });
  function paint() {
    buttons.forEach((b, i) => {
      const on = items[i].value === value;
      b.setAttribute("aria-checked", String(on));
      b.classList.toggle("on", on);
    });
    const target = buttons.find((b) => b.getAttribute("aria-checked") === "true") || buttons[0];
    buttons.forEach((b) => { b.tabIndex = b === target ? 0 : -1; });
  }
  buttons.forEach((b, i) => {
    b.addEventListener("click", () => {
      value = value === items[i].value ? null : items[i].value;
      paint();
      if (onChange) onChange(value, items[i]);
    });
    b.addEventListener("keydown", (e) => {
      let j = null;
      if (e.key === "ArrowDown" || e.key === "ArrowLeft") j = (i + 1) % buttons.length;
      else if (e.key === "ArrowUp" || e.key === "ArrowRight") j = (i - 1 + buttons.length) % buttons.length;
      if (j !== null) {
        e.preventDefault();
        buttons.forEach((x) => { x.tabIndex = -1; });
        buttons[j].tabIndex = 0;
        buttons[j].focus();
      }
    });
  });
  paint();
  return { get: () => value };
}

const category = radioGroup($("chips"), CATS, (v, it) => { if (v) say(it.label); });

/* ---------- location ---------- */

let coords = null;      // the confirmed location
let accuracy = null;
let pending = null;     // location chosen in the editor, not confirmed yet
let mapObj = null;
let manualChosen = false;   // true once the person confirmed a manual location

const LOC_STATES = {
  loading: "جارٍ تحديد موقعك…",
  ok: "تم تحديد الموقع",
  approx: "الموقع تقريبي، يرجى التأكد منه",
  denied: "تعذّر الوصول إلى الموقع، يُحدَّد الموقع يدوياً",
  manual: "تم تحديد الموقع يدوياً",
};
function setLocState(kind) {
  $("loc-state").dataset.state = kind;
  $("loc-state-text").textContent = LOC_STATES[kind];
}

async function describe(lat, lon) {
  try {
    const r = await fetch("/reverse?lat=" + lat + "&lon=" + lon);
    const d = await r.json();
    return d.address || null;
  } catch (e) { return null; }
}

function paintMeta() {
  const meta = $("loc-meta");
  meta.replaceChildren();
  if (!coords) return;
  const src = coords.source === "device" ? "من جهازك" : "إدخال يدوي";
  meta.append(el("div", "", "المصدر: " + src));
  if (accuracy) meta.append(el("div", "", "الدقة التقريبية: " + Math.round(accuracy) + " متراً"));
  const line = el("div", "", "الإحداثيات: ");
  const c = el("bdi", "coords", coords.lat.toFixed(5) + ", " + coords.lon.toFixed(5));
  c.setAttribute("dir", "ltr");
  line.append(c);
  meta.append(line);
}

let nearbyCall = 0;
async function showNearby(lat, lon) {
  const box = $("nearby");
  const mine = ++nearbyCall;
  box.hidden = true;
  box.replaceChildren();
  try {
    const r = await fetch("/nearby?lat=" + lat + "&lon=" + lon);
    if (!r.ok || mine !== nearbyCall) return;
    const d = await r.json();
    if (mine !== nearbyCall) return;
    const line = (label, x) => x ? label + ": " + x.name + " (حوالي " + x.distance_km + " كم)" : null;
    const lines = [line("أقرب مستشفى", d.hospital), line("أقرب مركز أمني", d.police)].filter(Boolean);
    if (!lines.length) return;
    lines.forEach((t) => box.append(el("p", "", t)));
    box.append(el("p", "muted", "ابقَ في مكان آمن إلى حين وصول المساعدة. المعلومة تقريبية من OpenStreetMap."));
    box.hidden = false;
  } catch (e) { box.hidden = true; }
}

async function commit(lat, lon, source, name, acc) {
  coords = { lat: lat, lon: lon, source: source };
  accuracy = acc || null;
  paintMeta();
  showNearby(lat, lon);
  let addr = name;
  if (!addr) {
    $("loc-address").textContent = "جارٍ قراءة العنوان…";
    addr = await describe(lat, lon);
    if (!coords || coords.lat !== lat || coords.lon !== lon) return;
  }
  $("loc-address").textContent = addr || "العنوان غير متاح، لكن الإحداثيات محفوظة";
  const approx = source === "device" && acc && acc > 300;
  setLocState(source === "device" ? (approx ? "approx" : "ok") : "manual");
  tell("تم تحديد موقعك. العنوان: " + (addr || "غير متاح") +
    (acc ? ". دقة الموقع التقريبية: " + Math.round(acc) + " متراً." : "."));
}

let locWatch = null;
function deviceLocation(thenClose) {
  setLocState("loading");
  clearTimeout(locWatch);
  if (!navigator.geolocation) { deniedLocation(); return; }
  let settled = false;
  locWatch = setTimeout(() => {
    if (settled) return;
    settled = true;
    deniedLocation();
  }, 10000);
  navigator.geolocation.getCurrentPosition(
    (p) => {
      clearTimeout(locWatch);
      settled = true;
      const editing = !$("loc-editor").hidden;
      if (thenClose || (!manualChosen && (!coords || (!editing && coords.source === "device")))) {
        commit(p.coords.latitude, p.coords.longitude, "device", null, p.coords.accuracy);
        if (thenClose) closeEditor(true);
      }
    },
    () => {
      if (settled) return;
      settled = true;
      clearTimeout(locWatch);
      deniedLocation();
    },
    { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
  );
}
function deniedLocation() {
  if (coords) { setLocState(coords.source === "device" ? "ok" : "manual"); return; }
  setLocState("denied");
  $("loc-address").textContent = "لم نتمكن من معرفة موقعك.";
  tell("تعذّر الوصول إلى الموقع. يُحدَّد الموقع يدوياً بالبحث عن عنوان.");
  openEditor(true);
}

function openEditor(focusSearch) {
  $("loc-editor").hidden = false;
  $("loc-edit").setAttribute("aria-expanded", "true");
  if (mapObj) setTimeout(() => mapObj.map.invalidateSize(), 50);
  if (coords) showPending(coords.lat, coords.lon, null, true);
  if (focusSearch) $("other-q").focus();
}
function closeEditor(keepFocus) {
  $("loc-editor").hidden = true;
  $("loc-edit").setAttribute("aria-expanded", "false");
  pending = null;
  $("loc-confirm").disabled = true;
  $("pending-address").textContent = "";
  if (!keepFocus) $("loc-edit").focus();
}

function showPending(lat, lon, name, silent) {
  pending = { lat: lat, lon: lon, name: name || null };
  const box = $("place-map");
  box.hidden = false;
  if (mapObj) {
    mapObj.map.invalidateSize();
    mapObj.marker.setLatLng([lat, lon]);
    mapObj.map.setView([lat, lon], 16);
  } else {
    mapObj = showMap(box, lat, lon, (la, lo) => showPending(la, lo, null, false));
  }
  $("loc-confirm").disabled = false;
  if (name) {
    $("pending-address").textContent = "الموقع المحدد: " + name;
  } else {
    $("pending-address").textContent = "جارٍ قراءة العنوان…";
    describe(lat, lon).then((a) => {
      if (pending && pending.lat === lat && pending.lon === lon) {
        pending.name = a;
        $("pending-address").textContent = "الموقع المحدد: " + (a || "العنوان غير متاح");
      }
    });
  }
}

async function searchPlace() {
  const q = $("other-q").value.trim();
  const out = $("other-results");
  out.replaceChildren();
  if (q.length < 3) { out.append(el("p", "muted", "يلزم ثلاثة أحرف على الأقل")); return; }
  try {
    const r = await fetch("/geocode?q=" + encodeURIComponent(q));
    const d = await r.json();
    if (!d.results.length) { out.append(el("p", "muted", "لم نجد هذا المكان، يمكن تجربة اسم آخر")); return; }
    announce("تم العثور على " + d.results.length + " نتائج");
    d.results.forEach((x) => {
      const b = el("button", "", x.name);
      b.type = "button";
      b.addEventListener("click", () => {
        showPending(x.lat, x.lon, x.name, false);
        announce("تم اختيار: " + x.name + ". يُضغط زر تأكيد الموقع.");
        $("loc-confirm").focus();
      });
      out.append(b);
    });
  } catch (e) {
    out.append(el("p", "", "تعذّر البحث الآن. حاول مرة أخرى."));
  }
}

$("loc-edit").addEventListener("click", () => { $("loc-editor").hidden ? openEditor(false) : closeEditor(false); });
$("loc-other").addEventListener("click", () => openEditor(true));
$("loc-device").addEventListener("click", () => { manualChosen = false; deviceLocation(true); });
$("other-search").addEventListener("click", searchPlace);
$("other-q").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); searchPlace(); } });
$("loc-cancel").addEventListener("click", () => closeEditor(false));
$("loc-confirm").addEventListener("click", () => {
  if (!pending) return;
  manualChosen = true;
  commit(pending.lat, pending.lon, "typed", pending.name, null);
  closeEditor(false);
});
$("loc-editor").addEventListener("keydown", (e) => { if (e.key === "Escape") closeEditor(false); });

/* ---------- send ---------- */

let current = null;
try { current = JSON.parse(sessionStorage.getItem(STORE) || "null"); } catch (e) { current = null; }
let sending = false;

function formError(text, focusEl) {
  $("form-msg-text").textContent = text;
  $("form-msg").hidden = false;
  buzz();
  if (focusEl) focusEl.focus();
}
function setSending(on) {
  sending = on;
  const b = $("send");
  b.disabled = on;
  b.setAttribute("aria-busy", String(on));
  $("send-text").textContent = on ? "جارٍ الإرسال…" : "إرسال البلاغ";
}

let reqId = null;
function newReqId() {
  if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 12);
}
const sleep = (ms) => new Promise((res) => setTimeout(res, ms));
function waitOnline(maxMs) {
  if (navigator.onLine !== false) return Promise.resolve();
  return new Promise((res) => {
    const done = () => { window.removeEventListener("online", done); clearTimeout(t); res(); };
    const t = setTimeout(done, maxMs);
    window.addEventListener("online", done);
  });
}
function formNote(text) {
  $("form-msg-text").textContent = text;
  $("form-msg").hidden = false;
}
async function postReport(body) {
  const delays = [0, 2000, 4000, 8000, 12000, 15000];
  let last = null;
  for (let i = 0; i < delays.length; i++) {
    if (i > 0) {
      formNote("تعذّر الإرسال، نعيد المحاولة تلقائياً (المحاولة " + (i + 1) + " من " + delays.length + ")…");
      await sleep(delays[i]);
    }
    if (navigator.onLine === false) {
      formNote("لا يوجد اتصال بالإنترنت. سيُرسَل بلاغك تلقائياً فور عودة الاتصال.");
      await waitOnline(20000);
    }
    try {
      const r = await fetch("/reports", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Request-Id": reqId },
        body: JSON.stringify(body),
      });
      if (r.ok) return await r.json();
      if (r.status !== 429 && r.status < 500) {
        const err = new Error(String(r.status));
        err.fatal = true;
        throw err;
      }
      last = new Error(r.status === 429 ? "rate" : String(r.status));
    } catch (e) {
      if (e.fatal) throw e;
      last = e;
    }
  }
  throw last || new Error("network");
}

async function send() {
  if (sending) return;
  $("form-msg").hidden = true;
  const text = $("text").value.trim();
  if (!coords) {
    formError("لم يتحدد موقع الحادث بعد. يُرجى الانتظار قليلاً أو اختيار الموقع يدوياً.", null);
    openEditor(true);
    return;
  }
  setSending(true);
  if (!reqId) reqId = newReqId();
  const body = {
    category: category.get() || "أخرى",
    text: text || null,
    latitude: coords.lat,
    longitude: coords.lon,
    injuries: null,
    weapon: null,
    in_danger: null,
    location_source: coords.source,
  };
  try {
    const data = await postReport(body);
    current = { id: data.id, token: data.token };
    try { sessionStorage.setItem(STORE, JSON.stringify(current)); } catch (e) { }
    reqId = null;
    $("form-msg").hidden = true;
    buzz();
    showStatus(true);
  } catch (e) {
    formError(e.message === "rate"
      ? "أُرسل بلاغ من هذا الجهاز قبل لحظات. يُرجى الانتظار بضع ثوانٍ ثم إعادة المحاولة."
      : "تعذّر إرسال البلاغ. يُرجى التحقق من الاتصال وإعادة المحاولة، وإن كان الخطر قائماً فاتصلوا بالرقم الرسمي للطوارئ.", null);
  }
  setSending(false);
}
$("send").addEventListener("click", send);

/* ---------- status ---------- */

let timer = null;
let rendered = 0;
let lastStage = null;
let waitingReply = null;
let agentSeen = 0;
let skippedQ = null;    // the question the person chose to skip

function paintAssess(sev) {
  const lv = LEVEL[sev];
  if (!lv) {
    $("assess-ic").replaceChildren(icon("info"));
    $("assess-text").textContent = "نقيّم حالتك الآن";
    $("assess-change").textContent = "يتحدّث التقدير كلما أضفت معلومة.";
    return;
  }
  $("assess-ic").replaceChildren(icon(lv.icon));
  $("assess-text").textContent = lv.text;
  let note = "يتحدّث التقدير كلما أضفت معلومة.";
  if (lastSeverity && lastSeverity !== sev) {
    const before = LEVEL[lastSeverity];
    note = before && lv.rank > before.rank
      ? "ارتفعت الأولوية بناءً على ما ذكرته، ونتابعك بشكل أسرع."
      : "تم تعديل التقدير، وما زلنا نتابع حالتك.";
    tell(note);
  } else if (lastSeverity === sev) {
    note = "التقدير ثابت حالياً، وسنُحدّثه إن تغيّر شيء.";
  }
  $("assess-change").textContent = note;
  lastSeverity = sev;
}

function paintSteps(done) {
  const ol = $("steps");
  ol.replaceChildren();
  STEP_NAMES.forEach((name, i) => {
    const li = el("li", i < done ? "done" : i === done ? "cur" : "");
    li.append(icon("check"));
    li.append(el("span", "", name));
    if (i < done) li.append(el("span", "sr-only", "مكتملة"));
    if (i === done) { li.setAttribute("aria-current", "step"); li.append(el("span", "sr-only", "الخطوة الحالية")); }
    ol.append(li);
  });
}

function bubble(m) {
  const mine = m.sender !== "agent";
  const b = el("div", "bubble " + (mine ? "me" : "agent"));
  b.append(el("span", "who", mine ? "أنت" : "معين"));
  b.append(el("span", "txt", m.text));
  return b;
}

function renderChat(msgs) {
  const chat = $("chat");
  if (msgs.length < rendered) { chat.replaceChildren(); rendered = 0; }
  msgs.slice(rendered).forEach((m) => {
    chat.append(bubble(m));
    if (m.sender === "agent") say(m.text);
  });
  rendered = msgs.length;
}

async function refresh() {
  if (!current) return;
  try {
    const r = await fetch("/reports/" + current.id + "/status?token=" + encodeURIComponent(current.token));
    if (r.status === 404) { resetAll(); return; }
    if (!r.ok) throw new Error(String(r.status));
    const s = await r.json();
    const st = STAGES[s.stage] || STAGES.processing;
    if (s.stage !== lastStage) {
      $("stage-text").textContent = st.text;
      paintSteps(st.done);
      if (lastStage !== null) tell(st.text);
      lastStage = s.stage;
    }
    renderChat(s.messages);
    paintAssess(s.severity);
    const agentCount = s.messages.filter((m) => m.sender === "agent").length;
    const wait = waitingReply && agentCount <= waitingReply.count && Date.now() - waitingReply.at < 45000;
    $("typing").hidden = !wait;
    if (!wait) waitingReply = null;
    agentSeen = agentCount;

    const need = s.stage === "needs_answer" && (s.open_question || "") !== skippedQ;
    if (need && $("answer-box").hidden) announce("سؤال قصير، ويمكنك تخطيه: " + (s.open_question || ""));
    $("answer-box").hidden = !need;
    if (need) $("aq").textContent = s.open_question || "سؤال قصير";
    $("msg-text").disabled = s.stage === "closed";
    $("msg-send").disabled = s.stage === "closed";
    $("status-msg").hidden = true;
    if (s.stage === "closed") clearInterval(timer);
  } catch (e) {
    $("status-msg-text").textContent = "انقطع الاتصال مؤقتاً، نعيد المحاولة…";
    $("status-msg").hidden = false;
  }
}

async function answer(yes) {
  $("yes").disabled = true;
  $("no").disabled = true;
  try {
    const r = await fetch("/reports/" + current.id + "/answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: current.token, yes: yes }),
    });
    if (!r.ok && r.status !== 409) throw new Error(String(r.status));
    $("answer-box").hidden = true;
    announce("وصل جوابك");
    await refresh();
  } catch (e) {
    $("status-msg-text").textContent = "تعذّر إرسال الجواب. يُرجى المحاولة مرة أخرى.";
    $("status-msg").hidden = false;
  }
  $("yes").disabled = false;
  $("no").disabled = false;
}
$("yes").addEventListener("click", () => answer(true));
$("no").addEventListener("click", () => answer(false));
$("skip").addEventListener("click", () => {
  skippedQ = $("aq").textContent;
  $("answer-box").hidden = true;
  announce("تم تخطي السؤال. يمكنك كتابة رسالة إن أردت.");
});

$("msg-send").addEventListener("click", async () => {
  const text = $("msg-text").value.trim();
  if (!text || !current) return;
  $("msg-send").disabled = true;
  $("status-msg").hidden = true;
  try {
    const r = await fetch("/reports/" + current.id + "/message", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: current.token, text: text }),
    });
    if (r.status === 429) {
      $("status-msg-text").textContent = "يُرجى الانتظار قليلاً قبل إرسال رسالة أخرى.";
      $("status-msg").hidden = false;
    } else if (!r.ok) {
      throw new Error(String(r.status));
    } else {
      $("msg-text").value = "";
      waitingReply = { count: agentSeen, at: Date.now() };
      announce("وصلت رسالتك");
      await refresh();
    }
  } catch (e) {
    $("status-msg-text").textContent = "تعذّر إرسال الرسالة. يُرجى المحاولة مرة أخرى.";
    $("status-msg").hidden = false;
  }
  $("msg-send").disabled = false;
});

function showStatus(announceReceipt) {
  $("form-view").hidden = true;
  $("status-view").hidden = false;
  $("rid").textContent = current.id;
  rendered = 0;
  lastStage = null;
  lastSeverity = null;
  skippedQ = null;
  $("chat").replaceChildren();
  paintAssess(null);
  refresh();
  clearInterval(timer);
  timer = setInterval(refresh, 3000);
  if (announceReceipt) {
    $("h-status").focus();
    tell("وصلنا بلاغك. ابقَ في مكان آمن.");
  }
}

function resetAll() {
  clearInterval(timer);
  try { sessionStorage.removeItem(STORE); } catch (e) { /* optional */ }
  current = null;
  reqId = null;
  setSending(false);
  $("status-view").hidden = true;
  $("form-view").hidden = false;
  $("main").focus();
}
$("new-btn").addEventListener("click", () => {
  if (window.confirm("بدء بلاغ جديد؟ لن تتمكن من متابعة هذا البلاغ هنا.")) resetAll();
});

const SAFE_URL = "https://www.bbc.com/arabic";
$("quick").addEventListener("click", () => {
  clearInterval(timer);
  try { window.speechSynthesis.cancel(); } catch (e) { }
  try { sessionStorage.clear(); } catch (e) { }
  try { localStorage.clear(); } catch (e) { }
  current = null;
  document.body.replaceChildren();
  document.title = "الأخبار";
  location.replace(SAFE_URL);
});

if (current) showStatus(false); else deviceLocation(false);