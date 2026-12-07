# SPEC: بازی بیست‌سؤالی (متن و صدا)

> منبع حقیقت برای رفتار بازی. هر معیار یک شناسه (`GM-n`) و دست‌کم یک تست دارد (ستون سوم، نام واقعی تست در `tests/`).
> قبل از تغییر رفتار: معیار را بنویس یا اصلاح کن؛ بعد تست را سبز کن؛ آخر بگو کدام معیار «تأییدنشده» است.

## هدف
کاربر با حداکثر ۲۰ پرسش بله/خیر (تایپ یا صدا) چیز مخفی را حدس بزند، بدون اینکه راز لو برود و بدون اینکه هزینه‌ی AI از کنترل خارج شود.

## خارج از محدوده (عمداً)
- ورود کاربر، امتیاز ماندگار، چند سرور (وضعیت بازی‌ها در حافظه است).
- ذخیره یا ارسال صدا از سمت ما (فقط متن تشخیص‌داده‌شده به سرور می‌رسد).

## معیارهای پذیرش
| شناسه | معیار | تست |
|---|---|---|
| GM-1 | خروجی مدل فقط یکی از `yes/no/unknown/invalid` است؛ هر چیز دیگر `invalid` می‌شود و چیزی لو نمی‌رود | `test_schema_is_an_enum_...`، `test_out_of_enum_or_malformed_...` |
| GM-2 | اسم چیز مخفی فقط در system prompt است و متن کاربر فقط در پیام کاربر | `test_secret_is_only_in_system_and_user_text_only_in_prompt` |
| GM-3 | تا پایان بازی، هیچ پاسخ `public()` یا HTTP نشانی از راز ندارد | `test_the_secret_never_leaves_public_...`، `test_full_round_and_secret_hidden_in_every_playing_response` |
| GM-4 | برد را **کد** تشخیص می‌دهد: کلمه‌ی کامل اسم در جمله (برد)، «ماهی» برای «ماه» (نه برد) | `test_saying_the_name_inside_a_sentence_...`، `test_a_near_name_is_not_a_win`، `test_mentions_is_whole_word_...` |
| GM-5 | ۲۰ پرسش؛ پرسش نامعتبر کم نمی‌شود؛ تکراری از کش جواب می‌گیرد، بی‌هزینه و بدون تماس AI | `test_twenty_wrong_questions_lose_the_game`، `test_invalid_question_does_not_consume_...`، `test_repeated_question_returns_cached_answer_...` |
| GM-6 | سقف ۴۰ تماس AI برای هر بازی؛ خطای AI چیزی مصرف نمی‌کند | `test_per_game_call_cap_stops_invalid_spam`، `test_ai_failure_records_nothing`، `test_ai_failure_is_503_and_nothing_is_consumed` |
| GM-7 | «چیز مخفی» در یک دسته تکراری پشت‌سرهم نمی‌آید (نه در واحد، نه روی HTTP) | `test_default_chooser_does_not_repeat_recent_items`، `test_real_chooser_over_http_varies_the_secret_in_a_category` |
| GM-8 | هر چیز در `items.json` برگه‌ی واقعیت سازگار دارد و برگه اسمش را لو نمی‌دهد | `test_dataset_is_valid_and_facts_do_not_contradict`، `test_no_fact_leaks_the_name` |
| GM-9 | وب: CSRF، فقط JSON، CSP بسته، میکروفون مجاز؛ متن کاربر هرگز HTML نمی‌شود | `test_csrf_json_and_game_required`، `test_security_headers_allow_microphone_...`، `test_user_text_is_never_rendered_as_html` |
| GM-10 | صدا: متن اول در کادر می‌آید، قابل ویرایش؛ بدون `SpeechRecognition` تایپ کار می‌کند | e2e: `test_voice_fills_the_text_...`، `test_editing_after_voice_counts_as_typed`، `test_browser_without_speech_recognition_...` |
| GM-11 | نرخ: ۴۲۹ دقیقه‌ای دوباره تلاش می‌شود، ۴۲۹ روزانه فوراً خطا می‌دهد؛ بدون کلید/بودجه‌ی ساعتی پیام روشن | `test_per_minute_429_retries_then_succeeds_...`، `test_missing_key_and_hourly_budget` |
| GM-12 | نگهبان commit: `.env` و کلید در کد بسته می‌شود، متن کلید هیچ‌جا چاپ نمی‌شود | `tests/test_hook.py` |
| GM-13 | ظاهر: فونت و کتابخانه‌ها محلی‌اند؛ با «کاهش حرکت» و بدون WebGL بازی کار می‌کند | e2e: `test_motion_layer_loads_locally_...`، `test_the_3d_background_...`، `test_the_local_persian_font_is_loaded` |

## تأییدنشده
- تشخیص گفتار فارسی با **میکروفون و Chrome واقعی** (فقط با `SpeechRecognition` جعلی سنجیده شده).
- صدای فارسی `speechSynthesis` روی همه‌ی سیستم‌ها؛ Safari و Firefox.
- رفتار زیر بار چند کاربر هم‌زمان؛ حافظه‌ی «چیزهای اخیر» مشترک بین همه‌ی بازیکن‌هاست (یک `shortcut` آگاهانه).
- دقت Gemini روی چیزهایی که برگه‌ی واقعیت ندارند.
