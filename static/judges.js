const JUDGE_KEY = "mueen_judge_key";
const keyState = document.getElementById("key-state");
const keyForm = document.getElementById("key-form");
const keyInput = document.getElementById("key-input");

function readKey() {
  try { return localStorage.getItem(JUDGE_KEY) || ""; } catch (e) { return ""; }
}

function showKeyState() {
  const has = !!readKey();
  keyState.textContent = has
    ? "المفتاح محفوظ على هذا المتصفح، والصفحات التالية تفتح بدون طلبه."
    : "اكتبوا المفتاح مرة واحدة.";
  keyForm.hidden = has;
}


const hit = location.hash.match(/k=([^&]+)/);
if (hit) {
  try { localStorage.setItem(JUDGE_KEY, decodeURIComponent(hit[1])); } catch (e) { /* storage blocked */ }
  history.replaceState(null, "", location.pathname);
}

document.getElementById("key-save").addEventListener("click", () => {
  const v = keyInput.value.trim();
  if (!v) return;
  try { localStorage.setItem(JUDGE_KEY, v); } catch (e) { /* storage blocked */ }
  keyInput.value = "";
  showKeyState();
});

document.getElementById("copy").addEventListener("click", async () => {
  const msg = document.getElementById("copy-msg");
  try {
    await navigator.clipboard.writeText(document.getElementById("demo-text").textContent);
    msg.textContent = " تم النسخ";
  } catch (e) {
    msg.textContent = " انسخوه يدوياً";
  }
});

showKeyState();