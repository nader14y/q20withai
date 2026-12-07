"use strict";
// ورودی صوتی با Web Speech API مرورگر (SpeechRecognition). هیچ صوتی به سرور ما نمی‌رود؛ فقط متن تشخیص‌داده‌شده.
// این فایل DOM ندارد: فقط یک پوشش کوچک که خطاها را به پیام فارسی تبدیل می‌کند.
(function (root) {
  const Ctor = root.SpeechRecognition || root.webkitSpeechRecognition;
  const ERRORS = {
    "not-allowed": "اجازه‌ی میکروفون داده نشد؛ از نوار آدرس مرورگر اجازه بده.",
    "service-not-allowed": "مرورگر اجازه‌ی تشخیص گفتار نمی‌دهد.",
    "audio-capture": "میکروفون پیدا نشد.",
    "no-speech": "صدایی شنیده نشد؛ دوباره امتحان کن.",
    "network": "برای تشخیص گفتار به اینترنت نیاز است.",
    "language-not-supported": "این مرورگر فارسی را برای گفتار پشتیبانی نمی‌کند.",
  };
  const clean = text => String(text).replace(/\s+/g, " ").trim();

  // handlers: onState("idle"|"listening"), onInterim(text), onFinal(text), onError(پیام فارسی)
  function create(handlers) {
    if (!Ctor) return null;
    const rec = new Ctor();
    rec.lang = "fa-IR";
    rec.interimResults = true;
    rec.continuous = false;
    rec.maxAlternatives = 1;
    let finalText = "";
    rec.onstart = () => { finalText = ""; handlers.onState("listening"); };
    rec.onresult = event => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i];
        if (result.isFinal) finalText += result[0].transcript; else interim += result[0].transcript;
      }
      if (interim) handlers.onInterim(clean(interim));
    };
    rec.onerror = event => { if (event.error !== "aborted") handlers.onError(ERRORS[event.error] || "تشخیص گفتار با خطا روبه‌رو شد."); };
    rec.onend = () => {
      handlers.onState("idle");
      if (clean(finalText)) handlers.onFinal(clean(finalText));
      finalText = "";
    };
    return { start: () => rec.start(), stop: () => rec.stop() };
  }

  root.Voice = { supported: Boolean(Ctor), create, clean, ERRORS };
})(window);
