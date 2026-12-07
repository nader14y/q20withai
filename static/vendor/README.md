# کتابخانه‌های بیرونی (کپی محلی؛ CSP اجازه‌ی CDN نمی‌دهد)

- `gsap.min.js` : GSAP 3.15.1 (npm: gsap). مجوز: https://gsap.com/standard-license
- `three-lite.js`: بخش‌های لازم از three 0.187.0 (MIT، متن مجوز: `THREE-LICENSE.txt`)، با esbuild کوچک شده.
  ساخت دوباره: در یک پوشه‌ی موقت `npm i three@0.187.0 esbuild`، فایل ورودی فقط `export { Scene, PerspectiveCamera, WebGLRenderer, … } from "three"` و
  `npx esbuild entry.js --bundle --minify --format=esm --outfile=three-lite.js` (فهرست کامل نام‌ها در بالای `fx.js` استفاده می‌شود).
