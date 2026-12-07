// نسخه‌ی ایستا: درخواست‌های /api/ را به پایتونِ Pyodide می‌دهد (app.js بدون تغییر). بارگذاری Pyodide چند ثانیه طول می‌کشد.
(() => {
  const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/";
  const files = ["textnorm.py", "answerer.py", "items.py", "game.py", "pages_api.py", "items.json"];
  const realFetch = window.fetch.bind(window);
  const ready = (async () => {
    await new Promise((ok, no) => { const s = document.createElement("script"); s.src = PYODIDE + "pyodide.js"; s.onload = ok; s.onerror = () => no(new Error("بارگذاری Pyodide ممکن نشد؛ اینترنت را بررسی کنید.")); document.head.append(s); });
    const py = await loadPyodide({ indexURL: PYODIDE });
    for (const f of files) py.FS.writeFile(f, await (await realFetch("py/" + f)).text());
    return py.runPython("import pages_api, json\nlambda m, p, b: json.dumps(pages_api.handle(m, p, json.loads(b)), ensure_ascii=False)");
  })();
  window.fetch = async (url, opt = {}) => {
    const path = new URL(url, location.href).pathname.replace(/^.*?(\/api\/)/, "/api/");
    if (!path.startsWith("/api/")) return realFetch(url, opt);
    const [status, data] = JSON.parse((await ready)(opt.method || "GET", path, opt.body || "null"));
    return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
  };
})();
