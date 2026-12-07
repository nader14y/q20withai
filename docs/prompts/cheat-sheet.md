# برگه‌ی تقلب

| می‌خواهم | کجا |
|---|---|
| جواب مدل را محدود کنم | `ANSWER_SCHEMA` (enum) در `answerer.py` |
| چیز تازه اضافه کنم | `items.json`: `facts` و `not`؛ بعد `pytest tests/test_items.py` |
| قانون بردن را عوض کنم | `Game.ask/guess` در `game.py` (نه prompt) |
| سقف‌ها | `QUESTIONS`، `MAX_CALLS` در `game.py`؛ `QUIZ_RPM` در `.env` |
| بدون AI اجرا کنم | `.env` را نگذارید؛ موتور ساده |
| دقت موتور را بسنجم | `python evaluate_engine.py --engine both` |
| میکروفون کار نمی‌کند | Chrome، `localhost`، اجازه‌ی نوار آدرس، اینترنت |

**سه قانون:** مدل فقط enum می‌گوید · راز فقط در system سمت سرور · کد تصمیم می‌گیرد.
