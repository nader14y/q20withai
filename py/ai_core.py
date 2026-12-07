"""زیرساخت اتصال به Gemini (همان مفهوم‌های جلسه‌های ۳ تا ۶): کلید از محیط، سقف تماس در ساعت، client با تلاش دوباره."""

import os
import re
import threading
import time
from collections import deque

# نام مدل‌ها زود عوض می‌شود؛ اگر خطای ۴۰۴ گرفتید QUIZ_AI_MODEL را در .env عوض کنید.
DEFAULT_MODEL = "gemini-3.5-flash-lite"


class AIError(Exception):
    """هر مشکلی که باعث شود AI در دسترس نباشد؛ پیامش برای کاربر است."""


class HourlyBudget:
    """سقف تعداد تماس با AI در هر ساعت (کنترل هزینه و سهمیه)."""

    def __init__(self, max_per_hour, clock=time.monotonic, message="سقف استفاده از AI در این ساعت پر شده؛ کمی بعد دوباره تلاش کنید."):
        self.max_per_hour, self.clock, self.message = max_per_hour, clock, message
        self._calls = deque()
        self._lock = threading.Lock()

    def check(self):
        # ponytail: شمارنده‌ی ساده در حافظه؛ برای چند سرور باید در دیتابیس باشد
        with self._lock:
            now = self.clock()
            while self._calls and now - self._calls[0] > 3600:
                self._calls.popleft()
            if len(self._calls) >= self.max_per_hour:
                raise AIError(self.message)
            self._calls.append(now)


def credentials(model):
    """کلید را از محیط می‌خواند و نام مدل را وارسی می‌کند؛ هرگز کلید را چاپ نمی‌کند."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise AIError("کلید GEMINI_API_KEY روی سرور تنظیم نشده است.")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", model):
        raise AIError("نام مدل نامعتبر است؛ باید نام واقعی مدل (فقط حروف لاتین و عدد) باشد.")
    return key


def make_client(key):
    from google import genai                  # فقط وقتی لازم است؛ تست‌ها و حالت بدون AI آن را وارد نمی‌کنند
    from google.genai import types
    return genai.Client(api_key=key, http_options=types.HttpOptions(
        timeout=60_000, retry_options=types.HttpRetryOptions(attempts=3, initial_delay=2, http_status_codes=[429, 503])))
