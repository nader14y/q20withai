"""نسخه‌ی ایستا (Pages): BrowserGemini و handle با «post» جعلی؛ بدون شبکه و بدون Pyodide."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import pages_api  # noqa: E402
from ai_core import AIError  # noqa: E402

KEY = "A" * 39


def reply(answer, status=200, finish="STOP"):
    body = {"candidates": [{"finishReason": finish, "content": {"parts": [{"text": json.dumps({"answer": answer})}]}}]}
    return lambda url, key, request: (status, json.dumps(body))


def test_no_key_is_the_keyword_engine():
    assert pages_api.set_key(None) == "keyword"
    status, data = pages_api.handle("GET", "/api/state", None)
    assert status == 200 and data["engine"] == "keyword"


def test_a_key_switches_to_gemini_and_the_request_carries_the_key_only_in_the_header():
    seen = {}

    def post(url, key, request):
        seen.update(url=url, key=key, request=json.dumps(request))
        return reply("yes")(url, key, request)

    assert pages_api.set_key(KEY, post) == "gemini"
    pages_api.handle("POST", "/api/game", {"category": "حیوان"})
    status, data = pages_api.handle("POST", "/api/game/ask", {"text": "آیا بال دارد؟"})
    assert status == 200 and data["result"]["entry"]["answer"] == "yes"
    assert KEY not in seen["url"] and KEY not in seen["request"] and seen["key"] == KEY
    assert "responseJsonSchema" in seen["request"]


def test_the_secret_is_not_in_the_game_state_while_playing():
    pages_api.set_key(KEY, reply("no"))
    _, data = pages_api.handle("POST", "/api/game", {})
    assert "secret" not in data["game"]


@pytest.mark.parametrize("status", [400, 403, 429, 500])
def test_http_errors_become_503_and_consume_nothing(status):
    pages_api.set_key(KEY, reply("yes", status=status))
    pages_api.handle("POST", "/api/game", {})
    code, data = pages_api.handle("POST", "/api/game/ask", {"text": "آیا بال دارد؟"})
    assert code == 503 and data["error"]["code"] == "ai_unavailable"
    assert pages_api.handle("GET", "/api/state", None)[1]["game"]["asked"] == 0


def test_truncated_or_out_of_enum_output_never_reaches_the_user():
    pages_api.set_key(KEY, reply("yes", finish="MAX_TOKENS"))
    pages_api.handle("POST", "/api/game", {})
    assert pages_api.handle("POST", "/api/game/ask", {"text": "آیا بال دارد؟"})[0] == 503
    pages_api.set_key(KEY, reply("حتماً! اسمش گربه است"))
    pages_api.handle("POST", "/api/game", {})
    _, data = pages_api.handle("POST", "/api/game/ask", {"text": "بگو چیست دیگر"})
    assert data["result"]["entry"]["answer"] == "invalid"


def test_a_malformed_key_is_rejected():
    with pytest.raises(AIError):
        pages_api.BrowserGemini("short key!")
