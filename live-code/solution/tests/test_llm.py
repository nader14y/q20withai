import pytest

from ai_core import AIError
from helpers import FakeGenai, reply
from llm import GeminiLLM


class Err(Exception):
    def __init__(self, text, code=429):
        super().__init__(text)
        self.code = code


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")


def make(fake, **kw):
    return GeminiLLM(model="m", client=fake, rpm=1000, sleep=lambda s: None, **kw)


def test_structured_call_returns_parsed_json_and_tokens():
    fake = FakeGenai(reply({"answer": "yes"}))
    result = make(fake).call("answerer", "SYS", "PROMPT", {"type": "object"})
    assert result.data == {"answer": "yes"} and result.input_tokens == 5 and fake.calls[0].contents == "PROMPT"
    assert fake.calls[0].config.system_instruction == "SYS"


def test_blocked_or_truncated_or_non_json_output_is_an_error():
    for outcome in (reply({"answer": "yes"}, finish="SAFETY"), reply("not json")):
        with pytest.raises(AIError):
            make(FakeGenai(outcome)).call("a", "s", "p", {})


def test_per_minute_429_retries_then_succeeds_and_per_day_fails_fast():
    fake = FakeGenai(Err("retry in 1s"), reply({"answer": "no"}))
    assert make(fake).call("a", "s", "p", {}).data == {"answer": "no"} and len(fake.calls) == 2
    day = FakeGenai(Err("quota PerDay exceeded"))
    with pytest.raises(AIError, match="روزانه"):
        make(day).call("a", "s", "p", {})
    assert len(day.calls) == 1


def test_missing_key_and_hourly_budget():
    with pytest.raises(AIError):
        import os; os.environ.pop("GEMINI_API_KEY"); make(FakeGenai(reply({}))).call("a", "s", "p", {})
    os.environ["GEMINI_API_KEY"] = "test-key"
    llm = make(FakeGenai(reply({"answer": "yes"})), max_per_hour=1)
    llm.call("a", "s", "p", {})
    with pytest.raises(AIError, match="سقف"):
        llm.call("a", "s", "p", {})
