"""نسخه‌ی ایستای بازی (GitHub Pages): همان game.py و موتور ساده، داخل مرورگر با Pyodide.
جای Flask را این تابع می‌گیرد: handle(method, path, body) -> (status, dict). AI و کلید در این نسخه نیست."""

from answerer import KeywordAnswerer
from game import GameError, GameStore
from items import CATEGORIES, load_items

_answerer = KeywordAnswerer()
_store = GameStore(load_items(), _answerer)
_current = None            # ponytail: یک بازی در هر تب؛ با تازه‌کردن صفحه از نو شروع می‌شود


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
