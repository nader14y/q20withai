"""نسخه‌ی ایستای بازی (GitHub Pages): همان game.py و موتور ساده، داخل مرورگر با Pyodide.
جای Flask را این تابع می‌گیرد: handle(method, path, body) -> (status, dict). AI و کلید در این نسخه نیست."""

import json
import re
from types import SimpleNamespace

from ai_core import DEFAULT_MODEL, AIError
from answerer import KeywordAnswerer, LLMAnswerer
from game import GameError, GameStore
from items import CATEGORIES, load_items

_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
_ERRORS = {400: "کلید Gemini معتبر نیست یا درخواست رد شد.", 403: "کلید Gemini معتبر نیست یا اجازه ندارد.",
           429: "سقف تماس Gemini پر است؛ چند ثانیه صبر کن و دوباره بپرس."}


def _xhr_post(url, key, body):
    """تماس هم‌زمان؛ این کد در Web Worker اجرا می‌شود، پس صفحه قفل نمی‌کند."""
    from js import XMLHttpRequest
    request = XMLHttpRequest.new()
    request.open("POST", url, False)
    request.setRequestHeader("Content-Type", "application/json")
    request.setRequestHeader("x-goog-api-key", key)
    request.send(json.dumps(body))
    return request.status, request.responseText


class BrowserGemini:
    """همان رابط llm.call برای LLMAnswerer، ولی مستقیم از مرورگر کاربر با کلید خودش به Google. کلید جای دیگری نمی‌رود."""

    def __init__(self, key, post=_xhr_post, model=DEFAULT_MODEL):
        if not re.fullmatch(r"[A-Za-z0-9_-]{20,100}", key or ""):
            raise AIError("قالب کلید Gemini درست نیست.")
        self._key, self._post, self._url = key, post, _ENDPOINT % model

    def call(self, agent, system, prompt, schema):
        body = {"system_instruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema}}
        try:
            status, text = self._post(self._url, self._key, body)
        except Exception as error:
            raise AIError("اتصال به Gemini ممکن نشد؛ اینترنت را بررسی کن.") from error
        if status != 200:
            raise AIError(_ERRORS.get(status, f"Gemini خطا داد ({status})."))
        try:
            candidate = json.loads(text)["candidates"][0]
            if candidate.get("finishReason") != "STOP":
                raise ValueError
            return SimpleNamespace(data=json.loads(candidate["content"]["parts"][0]["text"]))
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise AIError("جواب Gemini ناقص یا نامعتبر بود.") from error


_answerer = KeywordAnswerer()
_store = GameStore(load_items(), _answerer)
_current = None            # ponytail: یک بازی در هر تب؛ با تازه‌کردن صفحه از نو شروع می‌شود


def set_key(key, post=_xhr_post):
    """با کلید: موتور AI؛ بدون کلید: موتور ساده. کلید فقط در حافظه‌ی همین فرایند می‌ماند."""
    global _answerer, _store, _current
    _answerer = LLMAnswerer(BrowserGemini(key, post)) if key else KeywordAnswerer()
    _store, _current = GameStore(load_items(), _answerer), None
    return _answerer.name


def _game():
    game = _store.get(_current)
    if game is None:
        raise GameError("بازی‌ای در جریان نیست؛ بازی تازه شروع کنید.", 404, "no_game")
    return game


def _source(body):
    return "voice" if body.get("source") == "voice" else "text"


def handle(method, path, body):
    global _current
    try:
        if path == "/api/state":
            game = _store.get(_current)
            return 200, {"csrf_token": "static", "engine": _answerer.name, "categories": list(CATEGORIES), "game": game.public() if game else None}
        if method != "POST" or not isinstance(body, dict):
            raise GameError("درخواست نامعتبر است.", 400, "bad_request")
        if path == "/api/game":
            category = body.get("category")
            if category is not None and category not in CATEGORIES:
                raise GameError("دسته‌ی نامعتبر.", 400, "bad_category")
            _current = _store.create(category)
            return 201, {"game": _game().public()}
        if path in ("/api/game/ask", "/api/game/guess"):
            game = _game()
            run = game.ask if path.endswith("ask") else game.guess
            return 200, {"result": run(body.get("text"), _source(body)), "game": game.public()}
        if path == "/api/game/giveup":
            game = _game()
            game.give_up()
            return 200, {"game": game.public()}
        raise GameError("مسیر پیدا نشد.", 404, "not_found")
    except GameError as error:
        return error.status, {"error": {"code": error.code, "message": str(error)}}
    except AIError as error:
        return 503, {"error": {"code": "ai_unavailable", "message": str(error)}}
