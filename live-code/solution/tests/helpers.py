"""ابزار مشترک تست‌ها: چیز مخفی ثابت، LLM جعلی و client جعلی Gemini."""
import json
from types import SimpleNamespace

from llm import LLMResult

CAT = {"name": "گربه", "category": "حیوان", "aliases": ["گربه"], "facts": ["حیوان خانگی است", "چهار پا دارد", "شیر می‌خورد"],
       "not": ["پرنده است", "در آب زندگی می‌کند"]}
FISH = {"name": "ماهی", "category": "حیوان", "aliases": ["ماهی"], "facts": ["در آب زندگی می‌کند"], "not": ["پا دارد"]}


class FakeLLM:
    """جای GeminiLLM: جواب‌ها را به ترتیب می‌دهد و هر تماس را ثبت می‌کند."""

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def call(self, agent, system, prompt, schema):
        self.calls.append({"agent": agent, "system": system, "prompt": prompt, "schema": schema})
        value = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(value, Exception):
            raise value
        return LLMResult(value)


def reply(data, finish="STOP"):
    text = data if isinstance(data, str) else json.dumps(data)
    return SimpleNamespace(text=text, candidates=[SimpleNamespace(finish_reason=SimpleNamespace(name=finish))],
                           usage_metadata=SimpleNamespace(prompt_token_count=5, candidate_count=1, candidates_token_count=2))


class FakeGenai:
    def __init__(self, *outcomes):
        self.outcomes, self.calls, self.models = list(outcomes), [], self

    def generate_content(self, *, model, contents, config):
        self.calls.append(SimpleNamespace(model=model, contents=contents, config=config))
        outcome = self.outcomes.pop(0) if len(self.outcomes) > 1 else self.outcomes[0]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome
