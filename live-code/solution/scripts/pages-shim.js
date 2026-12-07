// نسخه‌ی ایستا: درخواست‌های /api/ را به پایتونِ Pyodide (در Worker) می‌دهد؛ app.js بدون تغییر.
// کلید Gemini (اختیاری) را کاربر می‌گذارد و فقط در مرورگر خودش می‌ماند؛ مستقیم به Google می‌رود.
(() => {
  const KEY = "q20.gemini-key";
  const read = () => { try { return localStorage.getItem(KEY) || sessionStorage.getItem(KEY) || ""; } catch { return ""; } };
  const worker = new Worker("static/pages-worker.js");
  worker.postMessage({ key: read() });
  const waiting = new Map();
  let counter = 0;
  worker.onmessage = ({ data }) => { const done = waiting.get(data.id); waiting.delete(data.id); if (done) data.fail ? done.no(new Error(data.fail)) : done.ok(JSON.parse(data.out)); };
  worker.onerror = () => waiting.forEach((done) => done.no(new Error("بارگذاری Pyodide ممکن نشد؛ اینترنت را بررسی کن.")));
  const realFetch = window.fetch.bind(window);
  window.fetch = async (url, opt = {}) => {
    const path = new URL(url, location.href).pathname.replace(/^.*?(\/api\/)/, "/api/");
    if (!path.startsWith("/api/")) return realFetch(url, opt);
    const id = ++counter;
    const [status, data] = await new Promise((ok, no) => { waiting.set(id, { ok, no }); worker.postMessage({ id, m: opt.method || "GET", p: path, b: opt.body || "null" }); });
    return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
  };

  function panel() {
    const start = document.getElementById("start");
    if (!start) return;
    const box = document.createElement("details");
    box.className = "byok";
    const have = !!read();
    box.innerHTML = '<summary>' + (have ? "🔑 کلید Gemini گذاشته شده" : "🔑 می‌خواهی با AI بازی کنی؟ (اختیاری)") + '</summary>' +
      '<p>کلید Gemini خودت را بگذار (از aistudio.google.com بگیر). کلید <b>فقط در همین مرورگر</b> می‌ماند و مستقیم به Google می‌رود؛ جای دیگری ارسال یا ذخیره نمی‌شود. روی رایانه‌ی مشترک «یادم بماند» را نزن.</p>' +
      '<input id="byok-key" type="password" autocomplete="off" spellcheck="false" placeholder="AIza…" dir="ltr">' +
      '<label><input id="byok-remember" type="checkbox"> در این مرورگر یادم بماند</label>' +
      '<div class="byok-actions"><button id="byok-save" type="button">فعال‌سازی AI</button>' + (have ? '<button id="byok-clear" type="button">حذف کلید</button>' : '') + '</div>';
    start.append(box);
    box.querySelector("#byok-save").onclick = () => {
      const key = box.querySelector("#byok-key").value.trim();
      if (!key) return;
      try { (box.querySelector("#byok-remember").checked ? localStorage : sessionStorage).setItem(KEY, key); } catch {}
      location.reload();
    };
    const clear = box.querySelector("#byok-clear");
    if (clear) clear.onclick = () => { try { localStorage.removeItem(KEY); sessionStorage.removeItem(KEY); } catch {} location.reload(); };
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", panel); else panel();
})();
