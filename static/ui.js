const $ = (id) => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
const ICONS = {
  warn: '<path d="M12 3.5l9.5 16.5h-19z"/><path d="M12 10v4.5M12 17v.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  moon: '<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>',
};
function icon(name) {
  const s = document.createElementNS(NS, "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  s.setAttribute("aria-hidden", "true");
  s.setAttribute("class", "ic");
  s.innerHTML = ICONS[name] || "";
  return s;
}
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function announce(text) {
  const sr = $("sr");
  if (!sr) return;
  sr.textContent = "";
  setTimeout(() => { sr.textContent = text; }, 60);
}
function agList(c) { return c.agencies ? c.agencies.split(",").join("، ") : "—"; }
// theme toggle shared by all console pages
(function () {
  const btn = $("theme-btn");
  if (!btn) return;
  function current() {
    const t = document.documentElement.getAttribute("data-theme");
    if (t) return t;
    return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  function paint() {
    const dark = current() === "dark";
    btn.replaceChildren(icon(dark ? "sun" : "moon"));
    btn.append(el("span", "", dark ? "فاتح" : "داكن"));
    btn.setAttribute("aria-label", dark ? "المظهر الحالي داكن. التبديل إلى الفاتح" : "المظهر الحالي فاتح. التبديل إلى الداكن");
  }
  btn.addEventListener("click", () => {
    const next = current() === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try { localStorage.setItem("mueen_theme", next); } catch (e) { /* optional */ }
    paint();
    announce(next === "dark" ? "تم تفعيل المظهر الداكن" : "تم تفعيل المظهر الفاتح");
  });
  paint();
})();