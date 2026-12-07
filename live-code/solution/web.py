"""بازی بیست‌سؤالی: وب. اجرا: python web.py   (نیاز به .env با GEMINI_API_KEY؛ بدون کلید با موتور ساده‌ی کلمه‌ای اجرا می‌شود)."""

import logging
import os
import secrets
import time
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, g, jsonify, render_template, request, session
from werkzeug.exceptions import HTTPException

from ai_core import AIError
from answerer import KeywordAnswerer, LLMAnswerer
from game import GameError, GameStore
from items import CATEGORIES, load_items

load_dotenv()
logger = logging.getLogger("twenty.web")


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("QUIZ_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
        SESSION_COOKIE_SECURE=os.environ.get("QUIZ_HTTPS") == "1",
        MAX_CONTENT_LENGTH=4096,
        ANSWERER=KeywordAnswerer(),         # پیش‌فرض بدون AI؛ تست‌ها همیشه قابل‌پیش‌بینی می‌مانند (web.py اجرایی AI را می‌گذارد)
        ITEMS=None, CHOOSER=None, CLOCK=time.monotonic,
    )
    if config:
        app.config.update(config)
    logging.getLogger("twenty").setLevel(logging.INFO)
    app.json.ensure_ascii = False
    answerer = app.config["ANSWERER"]
    store = GameStore(app.config["ITEMS"] or load_items(), answerer, chooser=app.config["CHOOSER"], clock=app.config["CLOCK"])
    app.extensions["game_store"] = store

    @app.before_request
    def prepare():
        g.request_id, g.started_at = secrets.token_hex(6), time.monotonic()
        if request.path.startswith("/api/") and request.method == "POST":
            expected, received = session.get("csrf_token"), request.headers.get("X-CSRF-Token", "")
            if not expected or not secrets.compare_digest(expected.encode(), received.encode()):
                raise GameError("نشست معتبر نیست؛ صفحه را تازه کنید.", 403, "csrf")
            if not request.is_json:
                raise GameError("بدنه‌ی درخواست باید JSON باشد.", 415, "invalid_json")

    @app.after_request
    def finish(response):
        response.headers.update({
            "X-Request-ID": g.request_id, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
            "X-Frame-Options": "DENY",
            # میکروفون با Web Speech API است و درخواست شبکه‌ی صفحه نیست؛ برای دسترسی به میکروفون Permissions-Policy لازم است
            "Permissions-Policy": "microphone=(self)",
            "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
                                       "font-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"})
        if request.path.startswith("/api/") or request.path == "/":
            response.headers["Cache-Control"] = "no-store"
        logger.info("request=%s method=%s path=%s status=%s ms=%.1f", g.request_id, request.method, request.path,
                    response.status_code, (time.monotonic() - g.started_at) * 1000)
        return response

    @app.errorhandler(GameError)
    def game_error(error):
        return jsonify(error={"code": error.code, "message": str(error), "request_id": g.request_id}), error.status

    @app.errorhandler(AIError)
    def ai_error(error):
        logger.warning("request=%s ai_unavailable", g.request_id)
        return jsonify(error={"code": "ai_unavailable", "message": str(error), "request_id": g.request_id}), 503

    @app.errorhandler(HTTPException)
    def http_error(error):
        messages = {400: "درخواست نامعتبر است.", 404: "مسیر پیدا نشد.", 405: "روش درخواست مجاز نیست.", 413: "حجم درخواست بیش از حد مجاز است."}
        return jsonify(error={"code": "http_error", "message": messages.get(error.code, "درخواست قابل پردازش نیست."),
                              "request_id": g.request_id}), error.code

    @app.errorhandler(Exception)
    def unexpected(error):
        logger.exception("Unexpected error request=%s", g.request_id)
        return jsonify(error={"code": "internal_error", "message": "خطایی رخ داد؛ دوباره تلاش کنید.", "request_id": g.request_id}), 500

    def payload():
        data = request.get_json()
        if not isinstance(data, dict):
            raise GameError("درخواست باید یک شیء JSON باشد.")
        return data

    def current():
        game = store.get(session.get("game_id"))
        if game is None:
            raise GameError("بازی‌ای در جریان نیست؛ بازی تازه شروع کنید.", 404, "no_game")
        return game

    def source_of(data):
        return "voice" if data.get("source") == "voice" else "text"

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/state")
    def state():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        game = store.get(session.get("game_id"))
        return jsonify(csrf_token=session["csrf_token"], engine=answerer.name, categories=list(CATEGORIES),
                       game=game.public() if game else None)

    @app.post("/api/game")
    def new_game():
        category = payload().get("category")
        if category is not None and category not in CATEGORIES:
            raise GameError("دسته‌ی نامعتبر.", 400, "bad_category")
        session["game_id"] = store.create(category)
        return jsonify(game=current().public()), 201

    @app.post("/api/game/ask")
    def ask():
        data = payload()
        game = current()
        result = game.ask(data.get("text"), source_of(data))
        return jsonify(result=result, game=game.public())

    @app.post("/api/game/guess")
    def guess():
        data = payload()
        game = current()
        result = game.guess(data.get("text"), source_of(data))
        return jsonify(result=result, game=game.public())

    @app.post("/api/game/giveup")
    def give_up():
        game = current()
        game.give_up()
        return jsonify(game=game.public())

    return app


if __name__ == "__main__":
    from waitress import serve
    from llm import GeminiLLM
    engine = LLMAnswerer(GeminiLLM()) if os.environ.get("GEMINI_API_KEY") else KeywordAnswerer()
    print(f"موتور بازی: {engine.name}" + ("" if engine.uses_llm else " (بدون کلید؛ برای AI فایل .env بسازید)"), flush=True)
    app = create_app({"ANSWERER": engine})
    host, port = os.environ.get("QUIZ_HOST", "127.0.0.1"), int(os.environ.get("QUIZ_PORT", "8000"))
    print(f"بیست سؤالی: http://{host}:{port}", flush=True)
    serve(app, host=host, port=port, threads=8)
