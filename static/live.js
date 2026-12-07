const KEY_NAME = "mueen_operator_key";
const SEVC = { "حرجة": "crit", "عالية": "high", "متوسطة": "med", "منخفضة": "low" };
const APPR = { pending: "بانتظار موافقة المشغّل", approved: "تمت الموافقة", rejected: "مرفوض" };
const headBox = document.getElementById("live-head");
const chatBox = document.getElementById("live-chat");
const traceBox = document.getElementById("live-trace");
const state = document.getElementById("live-state");
const fixedId = new URLSearchParams(location.search).get("id");
let shownId = null;
let seen = 0;

function getKey() {
  let k = sessionStorage.getItem(KEY_NAME);
  if (!k) {
    k = (window.prompt("مفتاح المشغّل") || "").trim();
    sessionStorage.setItem(KEY_NAME, k);
  }
  return k;
}

async function api(path) {
  const r = await fetch(path, { headers: { "x-operator-key": getKey() } });
  if (r.status === 401) { sessionStorage.removeItem(KEY_NAME); throw new Error("401"); }
  if (!r.ok) throw new Error(String(r.status));
  return r.json();
}

function paint(c) {
  if (shownId !== c.id || c.log.length < seen) {
    traceBox.replaceChildren();
    seen = 0;
    shownId = c.id;
  }
  const sev = tEl("span", "badge " + (SEVC[c.severity] || ""), c.severity || "لم تُصنَّف");
  const parts = [tEl("h2", "", "بلاغ #" + c.id), sev,
    tEl("span", "", c.incident_type || "النوع غير محدد"),
    tEl("span", "muted", c.agencies || "—")];
  if (APPR[c.approval]) parts.push(tEl("span", "badge appr " + c.approval, APPR[c.approval]));
  const row = tEl("div", "card-head big");
  row.append(...parts);
  headBox.replaceChildren(row);

  chatBox.replaceChildren(...c.messages.map((m) => tEl("div", "bubble " + m.sender, m.text)));

  c.log.slice(seen).forEach((x) => {
    const s = renderStep(x);
    s.classList.add("trace-new");
    traceBox.append(s);
  });
  if (c.log.length > seen && traceBox.lastElementChild) {
    traceBox.lastElementChild.scrollIntoView({ behavior: "smooth", block: "end" });
  }
  seen = c.log.length;
}

async function tick() {
  try {
    let id = fixedId;
    if (!id) {
      const cases = await api("/operator/cases");
      if (!cases.length) { state.textContent = "بانتظار بلاغ…"; return; }
      id = cases.reduce((a, b) => (b.id > a.id ? b : a)).id;
    }
    paint(await api("/operator/cases/" + id));
    state.textContent = "مباشر";
  } catch (e) {
    state.textContent = e.message === "401" ? "المفتاح غير صحيح، حدّثي الصفحة" : "نعيد المحاولة…";
  }
}

setInterval(tick, 2000);
tick();