"""یک تماس ساخت‌یافته (JSON schema) با Gemini، با شمارش توکن و صف سهمیه.

رابط ساده: llm.call(agent, system, prompt, schema) -> LLMResult. در تست‌ها به‌جای Gemini یک نمونه‌ی جعلی با همین رابط می‌دهیم.
"""

import json
import logging
import os
import re
import threading
import time
from dataclasses import dataclass

from ai_core import AIError, DEFAULT_MODEL, HourlyBudget, credentials, make_client
from ratelimit import RateLimiter

logger = logging.getLogger("twenty.ai")
DEFAULT_RPM = 14        # پلن رایگان: ۱۵ درخواست در دقیقه؛ یکی کمتر تا مرز نماند
QUOTA_RETRIES = 2


@dataclass
class LLMResult:
    data: dict
    input_tokens: int = 0
    output_tokens: int = 0


class GeminiLLM:
    def __init__(self, model=None, client=None, max_per_hour=300, clock=None, rpm=None, limiter=None, sleep=time.sleep):
        self.model = model or os.environ.get("QUIZ_AI_MODEL") or DEFAULT_MODEL
        self._client, self._sleep = client, sleep           # در تست‌ها یک client جعلی می‌دهیم
        self._limiter = limiter or RateLimiter(rpm or int(os.environ.get("QUIZ_RPM", DEFAULT_RPM)), sleep=sleep)
        self._lock = threading.Lock()
        self._budget = HourlyBudget(max_per_hour, **({"clock": clock} if clock else {}),
                                    message="سقف تماس بازی در این ساعت پر شده؛ کمی بعد دوباره تلاش کنید.")

    def _get_client(self, key):
        with self._lock:
            if self._client is None:
                self._client = make_client(key)
            return self._client

    def call(self, agent, system, prompt, schema):
        self._budget.check()
        key = credentials(self.model)
        from google.genai import types
        config = types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json",
                                             response_json_schema=schema)
        started = time.monotonic()
        for attempt in range(QUOTA_RETRIES + 1):
            self._limiter.acquire()                          # صف سهمیه: قبل از هر تماس
            try:
                response = self._get_client(key).models.generate_content(model=self.model, contents=prompt, config=config)
                break
            except Exception as error:
                if getattr(error, "code", None) != 429:
                    raise
                text = str(error)
                if "PerDay" in text or "per day" in text.lower():       # سهمیه‌ی روزانه: صبر فایده ندارد
                    raise AIError(f"سهمیه‌ی روزانه‌ی مدل {self.model} تمام شده؛ فردا یا با مدل دیگر امتحان کنید.") from error
                if attempt == QUOTA_RETRIES:
                    raise AIError("سقف تماس در دقیقه پر است؛ کمی بعد دوباره تلاش کنید.") from error
                self._sleep(_retry_delay(text))
        reason = response.candidates[0].finish_reason if response.candidates else None
        if getattr(reason, "name", reason) != "STOP":
            raise AIError("موتور بازی جواب کامل نداد (مسدود یا ناقمام).")
        try:
            data = json.loads(response.text)
        except (TypeError, ValueError) as error:
            raise AIError("خروجی موتور بازی JSON معتبر نبود.") from error
        usage = getattr(response, "usage_metadata", None)
        result = LLMResult(data, getattr(usage, "prompt_token_count", 0) or 0, getattr(usage, "candidates_token_count", 0) or 0)
        logger.info("llm agent=%s seconds=%.2f in=%s out=%s", agent, time.monotonic() - started, result.input_tokens, result.output_tokens)
        return result


def _retry_delay(text, default=30.0, cap=65.0):
    """«Please retry in 36.8s» یا retryDelay: '36s' را از پیام خطا می‌خواند."""
    match = re.search(r"retry in ([\d.]+)s", text) or re.search(r"retryDelay'?:?\s*'?(\d+)", text)
    return min(float(match.group(1)) + 1.0 if match else default, cap)
