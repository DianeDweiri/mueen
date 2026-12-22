const KEY_NAME = "mueen_operator_key";
const SEVC = { "حرجة": "crit", "عالية": "high", "متوسطة": "med", "منخفضة": "low" };
const APPR = { pending: "بانتظار موافقة المشغّل", approved: "تمت الموافقة", rejected: "مرفوض" };
const headBox = $("live-head");
const chatBox = $("live-chat");
const traceBox = $("live-trace");
const nearBox = $("live-nearby");
const state = $("live-state");
const mapBox = $("live-map");
const fixedId = new URLSearchParams(location.search).get("id");
let liveMap = null;
let mapSig = "";
let shownId = null;
let seen = 0;

// a judge key saved by /judges is used for this session
try {
  const jk = localStorage.getItem("mueen_judge_key");
  if (jk && !sessionStorage.getItem(KEY_NAME)) sessionStorage.setItem(KEY_NAME, jk);
} catch (e) { /* storage blocked */ }

function getKey() {
  let k = sessionStorage.getItem(KEY_NAME);
  if (!k) {
    k = (window.prompt("مفتاح المشغّل أو مفتاح التجربة") || "").trim();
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

function paintMap(c) {
  if (c.latitude === null || c.latitude === undefined) return;
  const nb = c.nearby || {};
  const sig = [c.latitude, c.longitude, (nb.hospital || {}).name, (nb.police || {}).name, (nb.fire_station || {}).name].join("|");
  if (!liveMap) {
    mapBox.textContent = "";
    liveMap = showMap(mapBox, c.latitude, c.longitude);
    mapSig = "";
  }
  if (!liveMap || sig === mapSig) return;
  mapSig = sig;
  liveMap.marker.setLatLng([c.latitude, c.longitude]);
  addNearby(liveMap, c);

  const nbText = (x) => x ? x.name + " (حوالي " + x.distance_km + " كم)" : "غير متاح";
  nearBox.replaceChildren(
    el("p", "", "أقرب مستشفى: " + nbText(nb.hospital)),
    el("p", "", "أقرب مركز أمني: " + nbText(nb.police)),
    ...(nb.fire_station ? [el("p", "", "أقرب مركز دفاع مدني: " + nbText(nb.fire_station))] : [])
  );
}

function paint(c) {
  if (shownId !== c.id || c.log.length < seen) {
    traceBox.replaceChildren();
    seen = 0;
    if (shownId !== c.id) {
      if (liveMap) { liveMap.map.remove(); liveMap = null; }
      mapSig = "";
      mapBox.textContent = "لا موقع مشارك بعد";
      nearBox.replaceChildren();
    }
    shownId = c.id;
  }
  const row = el("div", "card-head big");
  row.append(el("h2", "", "بلاغ #" + c.id));
  row.append(el("span", "badge " + (SEVC[c.severity] || "none"), c.severity || "لم تُصنَّف"));
  row.append(el("span", "", c.incident_type || "النوع غير محدد"));
  row.append(el("span", "muted", agList(c)));
  if (APPR[c.approval]) row.append(el("span", "badge appr " + c.approval, APPR[c.approval]));
  if (c.silent) row.append(el("span", "badge crit", "لم يرد المبلّغ"));
  headBox.replaceChildren(row);

  chatBox.replaceChildren(...c.messages.map((m) => {
    const b = el("div", "bubble " + m.sender);
    b.append(el("strong", "small", m.sender === "agent" ? "معين: " : "المبلّغ: "));
    b.append(document.createTextNode(m.text));
    return b;
  }));

  c.log.slice(seen).forEach((x) => {
    const s = renderStep(x);
    s.classList.add("trace-new");
    traceBox.append(s);
  });
  if (c.log.length > seen && traceBox.lastElementChild) {
    traceBox.lastElementChild.scrollIntoView({ behavior: "smooth", block: "end" });
  }
  seen = c.log.length;

  paintMap(c);
}

async function tick() {
  try {
    let id = fixedId;
    if (!id) {
      const cases = await api("/operator/cases");
      if (!cases.length) {
        state.textContent = "بانتظار بلاغ…";
        const mainEl = document.getElementById("main");
        const head = document.getElementById("live-head");
        if (mainEl) mainEl.classList.add("is-empty");
        if (head && !head.dataset.empty) {
          head.dataset.empty = "1";
          const p = document.createElement("p");
          p.textContent = "لا يوجد بلاغ نشط الآن. أرسل بلاغاً من صفحة المبلّغ ثم ارجع إلى هنا لترى قرارات الوكيل لحظة بلحظة. ";
          const a = document.createElement("a");
          a.href = "/";
          a.textContent = "فتح صفحة المبلّغ";
          p.append(a);
          head.replaceChildren(p);
        }
        return;
      }
      const mainOk = document.getElementById("main");
      if (mainOk) mainOk.classList.remove("is-empty");
      const headOk = document.getElementById("live-head");
      if (headOk) delete headOk.dataset.empty;
      id = cases.reduce((a, b) => (b.id > a.id ? b : a)).id;
    }
    paint(await api("/operator/cases/" + id));
    state.textContent = "مباشر";
  } catch (e) {
    state.textContent = e.message === "401" ? "المفتاح غير صحيح، تُحدَّث الصفحة لإعادة الإدخال" : "إعادة المحاولة…";
  }
}

setInterval(tick, 2000);
tick();