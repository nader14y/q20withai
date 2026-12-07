"""محدودکننده‌ی نرخ: حداکثر N تماس در هر پنجره‌ی ۶۰ ثانیه‌ای (سقف درخواست در دقیقه‌ی پلن رایگان Gemini).

چرا لازم است؟ ایجنت‌های موازی خیلی سریع تماس می‌گیرند. در آزمایش واقعی، یک اجرای تیم ۱۹ تماس را در ۱۹ ثانیه فرستاد
و اجرای بعدی با ۴۲۹ (سقف ۱۵ تماس در دقیقه) خورد. پنجره‌ی لغزان تا آزاد شدن جا صبر می‌کند، به‌جای شکستن کل کار.
"""

import threading
import time
from collections import deque


class RateLimiter:
    def __init__(self, max_calls, per_seconds=60.0, clock=time.monotonic, sleep=time.sleep):
        self.max_calls, self.per_seconds, self.clock, self.sleep = max_calls, per_seconds, clock, sleep
        self._calls = deque()
        self._lock = threading.Lock()

    def acquire(self, on_wait=None):
        """تا وقتی در پنجره جا نباشد صبر می‌کند؛ مدت صبر (ثانیه) را برمی‌گرداند.
        on_wait(ثانیه): قبل از هر صبر صدا زده می‌شود (رابط وب با آن «در صف سهمیه» را نشان می‌دهد)."""
        waited = 0.0
        while True:
            with self._lock:
                now = self.clock()
                while self._calls and now - self._calls[0] >= self.per_seconds:
                    self._calls.popleft()
                if len(self._calls) < self.max_calls:
                    self._calls.append(now)
                    return waited
                wait = self.per_seconds - (now - self._calls[0])
            if on_wait:
                on_wait(wait)
            self.sleep(wait)                                  # بیرون از قفل: ایجنت‌های دیگر هم بتوانند صف بگیرند
            waited += wait
