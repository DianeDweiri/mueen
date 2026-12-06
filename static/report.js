const CATS = ["حريق", "طبي", "حادث سير", "سرقة/اقتحام", "تهديد", "مشاجرة", "تعاطي مخدرات", "أخرى"];
const STAGES = {
  processing: "نراجع الحالة الآن…",
  needs_answer: "نحتاج جواباً قصيراً منك",
  with_operator: "وصل بلاغك إلى المشغّل وهو يراجعه الآن",
  agency_notified: "تم إبلاغ الجهة المختصة",
  closed: "أُغلق البلاغ",
};
const ORDER = ["processing", "needs_answer", "with_operator", "agency_notified", "closed"];
const STORE = "mueen_report";

const formView = document.getElementById("form-view");
const statusView = document.getElementById("status-view");
const chipsBox = document.getElementById("chips");
const textBox = document.getElementById("text");
const placeBox = document.getElementById("place");
const otherBtn = document.getElementById("other-btn");
const otherBox = document.getElementById("other-box");
const otherQ = document.getElementById("other-q");
const otherSearch = document.getElementById("other-search");
const otherResults = document.getElementById("other-results");
const sendBtn = document.getElementById("send");
const formMsg = document.getElementById("form-msg");
const stageBox = document.getElementById("stage");
const chat = document.getElementById("chat");
const answerBox = document.getElementById("answer-box");
const yesBtn = document.getElementById("yes");
const noBtn = document.getElementById("no");
const statusMsg = document.getElementById("status-msg");
const newBtn = document.getElementById("new-btn");
const stepsBox = document.getElementById("steps");
const msgBox = document.getElementById("msg-box");
const msgText = document.getElementById("msg-text");
const msgSend = document.getElementById("msg-send");

let category = null;
let coords = null;
let current = null;
let timer = null;
let waitingReply = null;
let agentSeen = 0;

try { current = JSON.parse(sessionStorage.getItem(STORE) || "null"); } catch (e) { current = null; }

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}


CATS.forEach((name) => {
  const b = el("button", "chip", name);
  b.type = "button";
  b.setAttribute("aria-pressed", "false");
  b.addEventListener("click", () => {
    category = category === name ? null : name;
    chipsBox.querySelectorAll(".chip").forEach((x) => {
      const on = x.textContent === category;
      x.classList.toggle("on", on);
      x.setAttribute("aria-pressed", String(on));
    });
  });
  chipsBox.append(b);
});

const FACTS = [
  { key: "injuries", q: "هل يوجد مصابون؟" },
  { key: "weapon", q: "هل استُخدم سلاح أو جرى التهديد به؟" },
  { key: "in_danger", q: "هل أنت أو أحد غيرك في خطر الآن؟" },
];
const facts = { injuries: null, weapon: null, in_danger: null };
const factsBox = document.getElementById("facts");

FACTS.forEach((f) => {
  const row = el("div", "fact-row");
  row.append(el("div", "fact-q", f.q));
  const btns = el("div", "fact-btns");
  const yes = el("button", "chip", "نعم");
  const no = el("button", "chip", "لا");
  yes.type = "button";
  no.type = "button";
  function pick(value) {
    facts[f.key] = facts[f.key] === value ? null : value;
    yes.classList.toggle("on", facts[f.key] === true);
    no.classList.toggle("on", facts[f.key] === false);
  }
  yes.addEventListener("click", () => pick(true));
  no.addEventListener("click", () => pick(false));
  btns.append(yes, no);
  row.append(btns);
  factsBox.append(row);
});

async function setPlace(lat, lon, source, label, accuracy) {
  coords = { lat: lat, lon: lon, source: source };
  placeBox.textContent = label || "تم تحديد الموقع";
  if (!label) {
    try {
      const r = await fetch("/reverse?lat=" + lat + "&lon=" + lon);
      const d = await r.json();
      if (d.address && coords && coords.lat === lat) placeBox.textContent = d.address;
    } catch (e) {}
  }
  if (accuracy && accuracy > 300 && coords && coords.lat === lat) {
    placeBox.textContent += " — الموقع تقريبي (±" + Math.round(accuracy) +
      " م). إن لم يكن صحيحاً اختر مكاناً آخر.";
  }
}

function showOther() { otherBox.hidden = false; }

function askLocation() {
  if (!navigator.geolocation) {
    placeBox.textContent = "تعذّر تحديد الموقع تلقائياً. اكتب المكان.";
    showOther();
    return;
  }
  navigator.geolocation.getCurrentPosition(
    (p) => { if (!coords) setPlace(p.coords.latitude, p.coords.longitude, "device", null, p.coords.accuracy); },
    () => {
      placeBox.textContent = "لم نتمكن من معرفة موقعك. اكتب المكان أدناه.";
      showOther();
    },
    { enableHighAccuracy: true, timeout: 15000 }
  );
}

async function searchOther() {
  const q = otherQ.value.trim();
  otherResults.replaceChildren();
  if (q.length < 3) { otherResults.append(el("p", "muted", "اكتب ثلاثة أحرف على الأقل")); return; }
  try {
    const r = await fetch("/geocode?q=" + encodeURIComponent(q));
    const d = await r.json();
    if (!d.results.length) {
      otherResults.append(el("p", "muted", "لم نجد هذا المكان، جرّب اسماً آخر"));
      return;
    }
    d.results.forEach((x) => {
      const b = el("button", "result", x.name);
      b.type = "button";
      b.addEventListener("click", () => {
        setPlace(x.lat, x.lon, "typed", x.name);
        otherResults.replaceChildren();
        otherBox.hidden = true;
      });
      otherResults.append(b);
    });
  } catch (e) {
    otherResults.append(el("p", "msg", "تعذّر البحث الآن. حاول مرة أخرى."));
  }
}

otherBtn.addEventListener("click", showOther);
otherSearch.addEventListener("click", searchOther);
if (!current) askLocation();

sendBtn.addEventListener("click", async () => {
  formMsg.textContent = "";
  const text = textBox.value.trim();
  if (!text && !category) { formMsg.textContent = "اختر نوع الحالة أو اكتب سطراً قصيراً"; return; }
  if (!coords) { formMsg.textContent = "ما زلنا نحدد موقعك. انتظر قليلاً أو اكتب مكان الحادث."; showOther(); return; }
  sendBtn.disabled = true;
  try {
    const r = await fetch("/reports", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        category: category,
        text: text || null,
        latitude: coords.lat,
        longitude: coords.lon,
        injuries: facts.injuries,
        weapon: facts.weapon,
        in_danger: facts.in_danger,
        location_source: coords.source,
      }),
    });
    if (!r.ok) throw new Error(r.status);
    const data = await r.json();
    current = { id: data.id, token: data.token };
    sessionStorage.setItem(STORE, JSON.stringify(current));
    showStatus();
  } catch (e) {
    formMsg.textContent = "تعذّر إرسال البلاغ. حاول مرة أخرى، وإن استمرت المشكلة اتصل بالرقم الرسمي للطوارئ.";
    sendBtn.disabled = false;
  }
});

function bubble(m) {
  return el("div", "bubble " + m.sender, m.text);
}

async function refresh() {
  if (!current) return;
  try {
    const r = await fetch("/reports/" + current.id + "/status?token=" + encodeURIComponent(current.token));
    if (r.status === 404) { reset(); return; }
    if (!r.ok) throw new Error(r.status);
    const s = await r.json();
    stageBox.textContent = STAGES[s.stage] || "";
    const bars = Math.min(4, Math.max(0, ORDER.indexOf(s.stage)) + 1);
    stepsBox.querySelectorAll("i").forEach((x, i) => x.classList.toggle("on", i < bars));
    chat.replaceChildren(...s.messages.map(bubble));
    const agentCount = s.messages.filter((m) => m.sender === "agent").length;
    if (waitingReply && agentCount <= waitingReply.count && Date.now() - waitingReply.at < 45000) {
      chat.append(el("div", "bubble agent typing", "معين يكتب…"));
    } else {
      waitingReply = null;
    }
    agentSeen = agentCount;
    answerBox.hidden = s.stage !== "needs_answer";
    msgBox.hidden = s.stage === "closed";
    statusMsg.textContent = "";
    if (s.stage === "closed") clearInterval(timer);
  } catch (e) {
    statusMsg.textContent = "انقطع الاتصال مؤقتاً، نعيد المحاولة…";
  }
}

async function answer(yes) {
  yesBtn.disabled = true;
  noBtn.disabled = true;
  answerBox.hidden = true;
  chat.append(bubble({ sender: "reporter", text: yes ? "نعم" : "لا" }));
  stageBox.textContent = "وصل جوابك، نراجع الحالة الآن…";
  try {
    const r = await fetch("/reports/" + current.id + "/answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: current.token, yes: yes }),
    });
    if (!r.ok && r.status !== 409) throw new Error(r.status);
    await refresh();
  } catch (e) {
    answerBox.hidden = false;
    statusMsg.textContent = "تعذّر إرسال جوابك. حاول مرة أخرى.";
  }
  yesBtn.disabled = false;
  noBtn.disabled = false;
}

function showStatus() {
  formView.hidden = true;
  statusView.hidden = false;
  refresh();
  clearInterval(timer);
  timer = setInterval(refresh, 3000);
}

function reset() {
  clearInterval(timer);
  sessionStorage.removeItem(STORE);
  current = null;
  waitingReply = null;
  agentSeen = 0;
  sendBtn.disabled = false;
  statusView.hidden = true;
  formView.hidden = false;
}

yesBtn.addEventListener("click", () => answer(true));
noBtn.addEventListener("click", () => answer(false));
newBtn.addEventListener("click", () => {
  if (window.confirm("بدء بلاغ جديد؟ لن تتمكن من متابعة هذا البلاغ هنا.")) reset();
});

msgSend.addEventListener("click", async () => {
  const text = msgText.value.trim();
  if (!text) return;
  msgSend.disabled = true;
  statusMsg.textContent = "";
  try {
    const r = await fetch("/reports/" + current.id + "/message", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: current.token, text: text }),
    });
    if (r.status === 429) { statusMsg.textContent = "انتظر قليلاً قبل إرسال رسالة أخرى."; }
    else if (!r.ok) { throw new Error(r.status); }
    else {
      msgText.value = "";
      chat.append(bubble({ sender: "reporter", text: text }));
      stageBox.textContent = "وصلت رسالتك، نراجع الحالة الآن…";
      waitingReply = { count: agentSeen, at: Date.now() };
      await refresh();
    }
  } catch (e) {
    statusMsg.textContent = "تعذّر إرسال الرسالة. حاول مرة أخرى.";
  }
  msgSend.disabled = false;
});

if (current) showStatus();

document.getElementById("quick").addEventListener("click", () => {
  document.body.replaceChildren();
  document.title = "";
  location.replace("about:blank");
});