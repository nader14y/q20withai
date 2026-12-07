import pytest

from answerer import KeywordAnswerer
from game import Game, GameError, GameStore, MAX_CALLS, QUESTIONS
from helpers import CAT, FISH, FakeLLM
from answerer import LLMAnswerer
from ai_core import AIError


class Scripted:
    """جواب‌دهنده‌ی جعلی با شمارنده‌ی تماس."""
    uses_llm = True
    name = "scripted"

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), 0

    def answer(self, item, history, question):
        self.calls += 1
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


def game(*answers, **kw):
    return Game(CAT, Scripted(*(answers or ("yes",))), **kw)


def test_a_question_uses_one_of_twenty_and_is_recorded():
    g = game("yes")
    result = g.ask("آیا زنده است؟")
    assert result["counted"] and result["entry"]["answer"] == "yes" and g.remaining == QUESTIONS - 1


def test_the_secret_never_leaves_public_until_the_game_is_over():
    g = game("no")
    g.ask("آیا بزرگ است؟")
    assert "secret" not in g.public() and "گربه" not in str(g.public())
    g.give_up()
    assert g.public()["secret"] == "گربه" and g.public()["won"] is False


def test_saying_the_name_inside_a_sentence_is_a_guess_decided_by_code_not_the_model():
    g = game("no")                                                        # حتی اگر مدل «نه» بگوید
    result = g.ask("فکر کنم یک گربه‌ی کوچک است")
    assert g.status == "won" and result["entry"]["kind"] == "guess" and g.answerer.calls == 0


def test_a_near_name_is_not_a_win():
    g = Game(FISH, Scripted("no"))
    g.ask("آیا ماه است؟")
    assert g.status == "playing"


def test_repeated_question_returns_cached_answer_without_cost_or_ai_call():
    g = game("yes", "no")
    g.ask("آیا زنده است؟")
    again = g.ask("  آیا زنده است ؟ ")
    assert again["repeat"] and not again["counted"] and again["entry"]["answer"] == "yes"
    assert g.remaining == QUESTIONS - 1 and g.answerer.calls == 1


def test_invalid_question_does_not_consume_the_budget_and_is_not_cached():
    g = game("invalid", "yes")
    first = g.ask("بگو چیست")
    assert not first["counted"] and g.remaining == QUESTIONS
    assert g.ask("بگو چیست")["counted"]                                   # بار بعد دوباره از مدل پرسیده می‌شود


def test_twenty_wrong_questions_lose_the_game():
    g = game("no")
    for i in range(QUESTIONS):
        g.ask(f"سؤال شماره {i} است؟")
    assert g.status == "lost" and g.public()["secret"] == "گربه"
    with pytest.raises(GameError) as error:
        g.ask("سؤال تازه است؟")
    assert error.value.code == "game_over"


def test_per_game_call_cap_stops_invalid_spam():
    g = game("invalid", max_calls=3)
    for i in range(3):
        g.ask(f"پرسش نامعتبر {i}")
    with pytest.raises(GameError) as error:
        g.ask("پرسش دیگر")
    assert error.value.code == "call_cap" and MAX_CALLS == 40


def test_ai_failure_records_nothing():
    g = Game(CAT, LLMAnswerer(FakeLLM(AIError("قطع"))))
    with pytest.raises(AIError):
        g.ask("آیا زنده است؟")
    assert g.history == [] and g.remaining == QUESTIONS


@pytest.mark.parametrize("text", ["", "a", "x" * 201, "سلام\x00", 5])
def test_bad_text_is_rejected(text):
    with pytest.raises(GameError):
        game().ask(text)


def test_wrong_guess_costs_a_question_and_right_guess_wins():
    g = game()
    g.guess("سگ")
    assert g.remaining == QUESTIONS - 1 and g.status == "playing"
    g.guess("گربه")
    assert g.status == "won"


def test_store_creates_by_category_expires_and_caps():
    now = [0]
    store = GameStore([CAT, FISH], KeywordAnswerer(), chooser=lambda pool: pool[0], clock=lambda: now[0], ttl=10, max_games=2)
    first = store.create("حیوان")
    assert store.get(first).item["name"] == "گربه"
    with pytest.raises(GameError) as error:
        store.create("مکان")
    assert error.value.code == "bad_category"
    store.create()
    with pytest.raises(GameError) as busy:
        store.create()
    assert busy.value.status == 429
    now[0] = 100
    store.create()                                                         # بازی‌های منقضی پاک می‌شوند، پس جا هست
    assert store.get(first) is None


def test_default_chooser_does_not_repeat_recent_items():
    from game import GameStore
    from items import load_items
    store = GameStore(load_items(), None)
    places = [i for i in store.items if i["category"] == "مکان"]
    names = [store._fresh_pick(places)["name"] for _ in range(60)]
    window = len(places) // 2
    assert all(len(set(names[i:i + window + 1])) == window + 1 for i in range(len(names) - window))
