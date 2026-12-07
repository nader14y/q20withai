"use strict";
// رابط بازی. هر متنی که از کاربر یا سرور می‌آید فقط با textContent نمایش داده می‌شود (نه innerHTML).
const $ = selector => document.querySelector(selector);
const DIGITS = "۰۱۲۳۴۵۶۷۸۹";
const fa = n => String(n).replace(/\d/g, d => DIGITS[d]);
let csrf = "", category = null, listening = null, game = null, speakNext = false, shown = null;
const gsap = window.gsap;
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches || !gsap;     // «کاهش حرکت»: بدون انیمیشن
const motion = (fn) => { if (!calm) fn(); };

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function api(path, body) {
  const response = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : { "Content-Type": "application/json", "X-CSRF-Token": csrf },
    body: body === undefined ? undefined : JSON.stringify(body), credentials: "same-origin", cache: "no-store" });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error?.message || "درخواست انجام نشد.");
  return data;
}

// ---------- نمایش ----------
function countTo(node, value) {                          // عدد حلقه نرم عوض می‌شود
  const from = shown ?? value;
  shown = value;
  if (calm || from === value) { node.textContent = fa(value); return; }
  const box = { n: from };
  gsap.to(box, { n: value, duration: 0.8, ease: "power2.out", onUpdate: () => { node.textContent = fa(Math.round(box.n)); } });
  gsap.fromTo(node, { scale: 1.18 }, { scale: 1, duration: 0.6, ease: "back.out(2)" });
}

function renderMeter(g) {
  const meter = $("#meter");
  if (meter.children.length !== g.limit) meter.replaceChildren(...Array.from({ length: g.limit }, () => el("i")));
  [...meter.children].forEach((dot, i) => { dot.dataset.used = i < g.asked ? "1" : "0"; });
  meter.setAttribute("aria-label", `${fa(g.remaining)} پرسش از ${fa(g.limit)} باقی مانده`);
  $("#remaining").textContent = `${fa(g.remaining)} پرسش مانده`;
  countTo($("#ring-num"), g.remaining);
  $("#ring-sub").textContent = `از ${fa(g.limit)}`;
  $("#stat-left").textContent = fa(g.remaining); $("#stat-asked").textContent = fa(g.asked);
  const ring = $("#ring");
  const offset = 653.5 * (1 - g.remaining / g.limit);
  if (calm) ring.setAttribute("stroke-dashoffset", String(offset));
  else gsap.to(ring, { attr: { "stroke-dashoffset": offset }, duration: 0.9, ease: "power3.out", overwrite: true });
  ring.classList.toggle("low", g.remaining <= 5);
}

function entryNode(h) {
  const bubble = el("div", "bubble", h.text);
  const who = h.source === "voice" ? el("span", "mic-badge", "🎤") : null;
  const answer = el("span", `answer ans-${h.answer}`, h.label);
  const kind = h.kind === "guess" ? el("span", "kind", "حدس") : null;
  const item = el("li", "entry", "");
  item.append(el("span", "num", fa(h.n)), ...(who ? [who] : []), ...(kind ? [kind] : []), bubble, answer);
  return item;
}

function render(g) {
  game = g;
  $("#start").hidden = true;
  $("#play").hidden = false;
  $("#category").textContent = g.category;
  renderMeter(g);
  const log = $("#log");
  while (log.children.length > g.history.length) log.lastChild.remove();
  g.history.slice(log.children.length).forEach(h => {
    const node = entryNode(h);
    log.append(node);
    motion(() => {
      gsap.from(node, { x: -36, opacity: 0, duration: 0.5, ease: "power3.out" });
      gsap.from(node.querySelector(".answer"), { scale: 0, duration: 0.6, delay: 0.25, ease: "back.out(3)" });
    });
    window.FX?.pulse(h.answer);
  });
  log.lastElementChild?.scrollIntoView({ block: "nearest" });
  const over = g.status !== "playing";
  $("#ask-form").hidden = over; $("#giveup").hidden = over;
  $("#end").hidden = !over;
  if (over) {
    $("#end-title").textContent = g.won ? `برنده شدی! 🎉 (با ${fa(g.asked)} پرسش)` : "این بار نشد؛ چیز مخفی این بود:";
    $("#end-secret").textContent = g.secret;
    $("#end-facts").replaceChildren(...g.facts.map(f => el("li", "", f)));
    $("#end").dataset.won = g.won ? "1" : "0";
    motion(() => {
      gsap.from("#end .gauge-card", { y: 40, opacity: 0, scale: 0.94, duration: 0.7, ease: "back.out(1.6)" });
      gsap.from("#end-secret", { scale: 0.3, opacity: 0, duration: 0.9, delay: 0.3, ease: "elastic.out(1,0.45)" });
      gsap.from("#end-facts li", { x: 24, opacity: 0, duration: 0.4, stagger: 0.1, delay: 0.6 });
    });
    if (g.won) window.FX?.burst();
  }
}

function showNote(result) {
  const note = $("#note");
  if (result.repeat) note.textContent = `قبلاً همین را پرسیده بودی: «${result.entry.label}» (از ${fa(20)} پرسش کم نشد).`;
  else if (!result.counted) note.textContent = result.entry.label + " (از پرسش‌ها کم نشد).";
  else note.textContent = "";
}

function speak(text) {
  if (!("speechSynthesis" in window) || !text) return;
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "fa-IR";
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utterance);
}

// ---------- ارسال ----------
async function submit(source = "text") {
  const text = $("#text").value.trim();
  const mode = document.querySelector('input[name="mode"]:checked').value;
  $("#error").textContent = "";
  if (!text) return;
  $("#send").disabled = true;
  try {
    const { result, game: g } = await api(mode === "guess" ? "/api/game/guess" : "/api/game/ask", { text, source });
    $("#text").value = "";
    showNote(result);
    render(g);
    if (($("#speak").checked || source === "voice" && speakNext) && result.entry) speak(result.entry.label);
  } catch (error) { $("#error").textContent = error.message; }
  finally { $("#send").disabled = false; $("#text").focus(); }
}
$("#ask-form").addEventListener("submit", event => { event.preventDefault(); submit($("#text").dataset.source || "text"); });
$("#text").addEventListener("input", () => { $("#text").dataset.source = "text"; });          // اگر بعد از گفتن دستی عوض کرد، «تایپ» حساب می‌شود

// ---------- میکروفون ----------
function setupVoice() {
  const hint = $("#voice-hint"), mic = $("#mic");
  const recognizer = window.Voice.supported && window.Voice.create({
    onState: state => { mic.dataset.state = state; mic.setAttribute("aria-pressed", String(state === "listening")); },
    onInterim: text => { $("#text").value = text; },
    onFinal: text => {
      $("#text").value = text; $("#text").dataset.source = "voice";
      if ($("#auto-send").checked) submit("voice");
      else { hint.textContent = "این متن را شنیدم؛ اگر درست است «بپرس» را بزن (می‌توانی اصلاحش کنی)."; $("#text").focus(); }
    },
    onError: message => { hint.textContent = message; },
  });
  if (!recognizer) {
    mic.disabled = true; mic.dataset.state = "unsupported";
    hint.textContent = "این مرورگر تشخیص گفتار ندارد (Chrome را امتحان کن)؛ فعلاً تایپ کن.";
    return;
  }
  hint.textContent = "میکروفون را بزن و پرسشت را بگو؛ قبل از ارسال می‌توانی متن را اصلاح کنی.";
  mic.addEventListener("click", () => {
    if (mic.dataset.state === "listening") return recognizer.stop();
    speakNext = true;
    try { recognizer.start(); } catch { /* شروع دوباره‌ی همزمان؛ نادیده */ }
  });
}

// ---------- شروع ----------
async function newGame() {
  $("#start-error").textContent = "";
  try {
    const { game: g } = await api("/api/game", { category });
    $("#log").replaceChildren(); $("#note").textContent = ""; $("#text").value = ""; $("#error").textContent = "";
    shown = null;
    render(g);
    motion(() => {
      gsap.from("#play .side > *, #play .center, #play .panel", { y: 36, opacity: 0, duration: 0.7, stagger: 0.12, ease: "power3.out" });
      gsap.from("#play .ring-fg", { attr: { "stroke-dashoffset": 653.5 }, duration: 1.2, ease: "power2.out" });
    });
    window.FX?.pulse("yes");
    $("#text").focus();
  } catch (error) { $("#start-error").textContent = error.message; }
}
$("#new-game").addEventListener("click", newGame);
document.addEventListener("pointerdown", e => { const b = e.target.closest?.(".primary, .chip, .ghost"); if (b) motion(() => gsap.fromTo(b, { scale: 0.94 }, { scale: 1, duration: 0.5, ease: "elastic.out(1,0.5)" })); });
$("#again").addEventListener("click", () => { $("#end").hidden = true; $("#start").hidden = false; $("#play").hidden = true; window.scrollTo({ top: 0 }); });
$("#giveup").addEventListener("click", async () => {
  try { render((await api("/api/game/giveup", {})).game); } catch (error) { $("#error").textContent = error.message; }
});

function renderCategories(names) {
  const chips = $("#categories");
  const make = (value, label) => {
    const button = el("button", "chip", label);
    button.type = "button"; button.dataset.value = value ?? ""; button.setAttribute("aria-pressed", String(value === category));
    button.addEventListener("click", () => { category = value; [...chips.children].forEach(c => c.setAttribute("aria-pressed", String((c.dataset.value || null) === value))); });
    return button;
  };
  chips.replaceChildren(make(null, "هر چیزی"), ...names.map(n => make(n, n)));
}

function intro() {                                          // ورود اولیه‌ی صفحه
  motion(() => {
    const tl = gsap.timeline({ defaults: { ease: "power3.out" } });
    tl.from(".top > *", { y: -24, opacity: 0, duration: 0.6, stagger: 0.12 })
      .from("#start .gauge-card", { y: 40, opacity: 0, scale: 0.95, duration: 0.8 }, "-=0.3")
      .from("#start .ring-fg", { attr: { "stroke-dashoffset": 653.5 }, duration: 1.4, ease: "power2.inOut" }, "-=0.5")
      .from("#start .ring-text > *", { y: 14, opacity: 0, duration: 0.5, stagger: 0.1 }, "-=1")
      .from("#start .chip", { y: 16, opacity: 0, duration: 0.4, stagger: 0.07 }, "-=0.6");
  });
}

function buildWave() {                                    // موج تزیینی؛ هنگام گوش دادن متحرک می‌شود
  $(".wave").replaceChildren(...Array.from({ length: 34 }, (_, i) => {
    const bar = el("i");
    bar.style.setProperty("--h", `${20 + Math.round(Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.6)) * 80)}%`);
    bar.style.setProperty("--d", `${(i % 7) * 0.09}s`);
    return bar;
  }));
}

async function init() {
  buildWave();
  setupVoice();
  const state = await api("/api/state");
  csrf = state.csrf_token;
  $("#engine").textContent = state.engine === "gemini" ? "موتور: AI (Gemini)" : "موتور: ساده (بدون AI)";
  $("#engine").dataset.engine = state.engine;
  renderCategories(state.categories);
  intro();
  if (state.game) render(state.game);                       // بعد از تازه‌کردن صفحه، بازی ادامه دارد
}
init().catch(error => { $("#start-error").textContent = error.message; });
