// پایتون (Pyodide) در Web Worker اجرا می‌شود تا تماس با Gemini صفحه را قفل نکند.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/";
importScripts(PYODIDE + "pyodide.js");
const files = ["textnorm.py", "ai_core.py", "answerer.py", "items.py", "game.py", "pages_api.py", "items.json"];
let giveKey;
const keyArrives = new Promise((ok) => (giveKey = ok));
const ready = (async () => {
  const py = await loadPyodide({ indexURL: PYODIDE });
  for (const f of files) py.FS.writeFile(f, await (await fetch("../py/" + f)).text());
  py.runPython("import pages_api, json\ndef _h(m, p, b):\n    return json.dumps(pages_api.handle(m, p, json.loads(b)), ensure_ascii=False)");
  py.globals.set("_key", (await keyArrives) || "");
  py.runPython("try:\n    pages_api.set_key(_key or None)\nexcept Exception:\n    pages_api.set_key(None)");   // کلید بدقالب: موتور ساده
  return py.globals.get("_h");
})();
onmessage = async ({ data }) => {
  if ("key" in data) return giveKey(data.key);
  try { postMessage({ id: data.id, out: (await ready)(data.m, data.p, data.b) }); }
  catch (error) { postMessage({ id: data.id, fail: String(error) }); }
};
