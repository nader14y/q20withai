# انتشار روی GitHub Pages (نسخه‌ی ایستا)

GitHub Pages فقط فایل ایستا سرو می‌کند و Flask، کلید AI و سرور ندارد. پس این نسخه **همان `game.py` و موتور ساده را داخل مرورگر با Pyodide** اجرا می‌کند.

| | نسخه‌ی کامل (`python web.py`) | نسخه‌ی Pages |
|---|---|---|
| موتور | Gemini یا ساده | **فقط ساده (بدون AI)** |
| کلید API | `.env` روی سرور | ندارد (و نباید داشته باشد) |
| وضعیت بازی | حافظه‌ی سرور | حافظه‌ی همان تب؛ با تازه‌کردن صفحه از نو |
| لازم دارد | Python | اینترنت برای بارگذاری Pyodide از jsDelivr (چند ثانیه‌ی اول) |

## ساخت
```bash
cd live-code/solution
python scripts/build_pages.py      # خروجی: build/pages
```
فایل‌ها: `scripts/pages_api.py` (جای Flask)، `scripts/pages-shim.js` (درخواست‌های `/api/` را به پایتون می‌دهد؛ `app.js` بدون تغییر).

## انتشار
محتوای `build/pages` را روی شاخه‌ی `gh-pages` بگذارید. بعد در GitHub: **Settings ← Pages ← Source: Deploy from a branch ← `gh-pages` / `/ (root)`**.
آدرس: `https://<نام‌کاربری>.github.io/<نام‌ریپو>/`

## نکته‌ها
- ریپوی Private در پلن رایگان GitHub **Pages ندارد**؛ ریپو را Public کنید (کلید در ریپو نیست) یا پلن Pro. سایت منتشرشده همیشه عمومی است.
- CSP نسخه‌ی Pages `https://cdn.jsdelivr.net` و `'wasm-unsafe-eval'` را اضافه دارد؛ بقیه بسته است.
- میکروفون روی HTTPS کار می‌کند (آدرس github.io).
