"""ساخت نسخه‌ی ایستا برای GitHub Pages در build/pages:  python scripts/build_pages.py"""

import re
import shutil
from pathlib import Path

root = Path(__file__).resolve().parent.parent
out = root / "build" / "pages"
shutil.rmtree(out, ignore_errors=True)
(out / "py").mkdir(parents=True)
shutil.copytree(root / "static", out / "static")
for name in ("pages-shim.js", "pages-worker.js", "pages-byok.css"):
    shutil.copy(root / "scripts" / name, out / "static" / name)
for name in ("textnorm.py", "ai_core.py", "answerer.py", "items.py", "game.py", "items.json"):
    shutil.copy(root / name, out / "py" / name)
shutil.copy(root / "scripts" / "pages_api.py", out / "py" / "pages_api.py")

html = (root / "templates" / "index.html").read_text(encoding="utf-8")
html = re.sub(r"\{\{ url_for\('static', filename='([^']+)'\) \}\}", r"static/\1", html)
html = html.replace('href="/"', 'href="./"')
csp = ("default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval'; worker-src 'self'; style-src 'self'; img-src 'self' data:; "
       "connect-src 'self' https://cdn.jsdelivr.net https://generativelanguage.googleapis.com; font-src 'self'; base-uri 'self'")
html = html.replace("<title>", f'<meta http-equiv="Content-Security-Policy" content="{csp}">\n  <link rel="stylesheet" href="static/pages-byok.css">\n  <script src="static/pages-shim.js"></script>\n  <title>', 1)
(out / "index.html").write_text(html, encoding="utf-8")
(out / ".nojekyll").write_text("")
print("ساخته شد:", out)
