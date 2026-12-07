import pytest

from answerer import KeywordAnswerer, LLMAnswerer
from helpers import CAT, FakeLLM
from ai_core import AIError
from web import create_app


def client(answerer=None, **cfg):
    app = create_app({"TESTING": True, "SECRET_KEY": "t", "ITEMS": [CAT], "CHOOSER": lambda pool: pool[0],
                      "ANSWERER": answerer or KeywordAnswerer(), **cfg})
    c = app.test_client()
    token = c.get("/api/state").get_json()["csrf_token"]
    c.h = {"X-CSRF-Token": token}
    return c


def post(c, path, body=None):
    return c.post(path, json=body if body is not None else {}, headers=c.h)


def test_state_reports_engine_and_categories_without_secret():
    c = client()
    data = c.get("/api/state").get_json()
    assert data["engine"] == "keyword" and "حیوان" in data["categories"] and data["game"] is None


def test_full_round_and_secret_hidden_in_every_playing_response():
    c = client()
    started = post(c, "/api/game", {"category": "حیوان"})
    assert started.status_code == 201 and "گربه" not in started.get_data(as_text=True)
    answer = post(c, "/api/game/ask", {"text": "آیا چهار پا دارد؟", "source": "voice"})
    body = answer.get_json()
    assert body["result"]["entry"]["answer"] == "yes" and body["game"]["history"][0]["source"] == "voice"
    assert "گربه" not in answer.get_data(as_text=True)
    won = post(c, "/api/game/guess", {"text": "گربه"}).get_json()["game"]
    assert won["won"] and won["secret"] == "گربه"
    assert post(c, "/api/game/ask", {"text": "سؤال تازه؟"}).status_code == 409


def test_state_after_reload_keeps_the_game():
    c = client()
    post(c, "/api/game")
    assert c.get("/api/state").get_json()["game"]["remaining"] == 20


def test_csrf_json_and_game_required():
    c = client()
    assert c.post("/api/game", json={}).status_code == 403
    assert c.post("/api/game", data="x", headers=c.h).status_code == 415
    assert post(c, "/api/game/ask", {"text": "سلام؟"}).status_code == 404
    assert post(c, "/api/game", {"category": "نامعتبر"}).status_code == 400
    post(c, "/api/game")
    assert post(c, "/api/game/ask", {"text": 5}).status_code == 400
    assert c.post("/api/game/ask", data="x" * 5000, headers={**c.h, "Content-Type": "application/json"}).status_code == 413


def test_ai_failure_is_503_and_nothing_is_consumed():
    c = client(LLMAnswerer(FakeLLM(AIError("قطع"))))
    post(c, "/api/game")
    assert post(c, "/api/game/ask", {"text": "آیا زنده است؟"}).status_code == 503
    assert c.get("/api/state").get_json()["game"]["remaining"] == 20


def test_security_headers_allow_microphone_but_no_external_sources():
    r = client().get("/")
    assert r.headers["Permissions-Policy"] == "microphone=(self)"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"] and r.headers["X-Frame-Options"] == "DENY"
    assert 'dir="rtl"' in r.get_data(as_text=True)


def test_giveup_reveals_secret():
    c = client()
    post(c, "/api/game")
    assert post(c, "/api/game/giveup").get_json()["game"]["secret"] == "گربه"


def test_real_chooser_over_http_varies_the_secret_in_a_category():
    app = create_app({"TESTING": True, "SECRET_KEY": "t", "ANSWERER": KeywordAnswerer()})   # بدون CHOOSER ثابت
    secrets_seen = []
    for _ in range(12):
        c = app.test_client()
        h = {"X-CSRF-Token": c.get("/api/state").get_json()["csrf_token"]}
        c.post("/api/game", json={"category": "غذا"}, headers=h)
        secrets_seen.append(c.post("/api/game/giveup", json={}, headers=h).get_json()["game"]["secret"])
    assert len(set(secrets_seen)) >= 5
    assert all(a != b for a, b in zip(secrets_seen, secrets_seen[1:]))
