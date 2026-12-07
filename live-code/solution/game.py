"""منطق بازی بیست‌سؤالی (بدون Flask و بدون AI؛ پس کامل قابل‌تست است).

  • چیز مخفی تا پایان بازی هرگز از Game بیرون نمی‌رود (public() آن را نشان نمی‌دهد).
  • گفتن اسم چیز مخفی (حتی داخل جمله) «حدس» حساب می‌شود و کد تصمیم می‌گیرد، نه مدل.
  • پرسش تکراری یا نامعتبر از ۲۰ تا کم نمی‌کند؛ سقف تماس AI هم برای هر بازی هست.
"""

import secrets
import threading
import time
import unicodedata

from textnorm import mentions, norm
from answerer import LABELS

QUESTIONS = 20
MAX_CALLS = 40            # سقف تماس AI در هر بازی (پرسش‌های تکراری و حدس‌ها تماس ندارند)
MAX_TEXT = 200


class GameError(Exception):
    def __init__(self, message, status=400, code="invalid_request"):
        super().__init__(message)
        self.status, self.code = status, code


def clean_text(text):
    if not isinstance(text, str):
        raise GameError("متن باید رشته باشد.")
    text = unicodedata.normalize("NFKC", text).strip()
    if not 2 <= len(text) <= MAX_TEXT or any(unicodedata.category(c).startswith("C") and c != "‌" for c in text):
        raise GameError(f"متن باید ۲ تا {MAX_TEXT} نویسه و بدون نویسه‌ی کنترلی باشد.")
    return text


class Game:
    def __init__(self, item, answerer, limit=QUESTIONS, max_calls=MAX_CALLS):
        self.item, self.answerer, self.limit, self.max_calls = item, answerer, limit, max_calls
        self.history, self.status, self.calls = [], "playing", 0
        self._cache = {}
        self._lock = threading.Lock()

    @property
    def remaining(self):
        return self.limit - len(self.history)

    def _require_playing(self):
        if self.status != "playing":
            raise GameError("بازی تمام شده؛ یک بازی تازه شروع کنید.", 409, "game_over")

    def _record(self, kind, text, answer, source):
        entry = {"n": len(self.history) + 1, "kind": kind, "text": text, "answer": answer,
                 "label": LABELS.get(answer, "درست است! 🎉" if answer == "correct" else answer), "source": source}
        self.history.append(entry)
        if answer == "correct":
            self.status = "won"
        elif self.remaining <= 0:
            self.status = "lost"
        return entry

    def ask(self, text, source="text"):
        with self._lock:
            self._require_playing()
            text = clean_text(text)
            if mentions(text, self.item["aliases"]):                       # اسم را گفته: حدس است، نه پرسش
                return {"entry": self._record("guess", text, "correct", source), "counted": True, "repeat": False}
            key = norm(text)
            if key in self._cache:                                        # تکراری: جواب قبلی، بدون کم شدن از ۲۰ و بدون تماس AI
                answer = self._cache[key]
                return {"entry": {"text": text, "answer": answer, "label": LABELS[answer]}, "counted": False, "repeat": True}
            if self.calls >= self.max_calls:
                raise GameError("سقف تماس این بازی پر شد؛ بازی تازه شروع کنید.", 429, "call_cap")
            self.calls += 1
            answer = self.answerer.answer(self.item, self.history, text)  # ممکن است AIError بدهد؛ چیزی ثبت نمی‌شود
            if answer == "invalid":
                return {"entry": {"text": text, "answer": "invalid", "label": LABELS["invalid"]}, "counted": False, "repeat": False}
            self._cache[key] = answer
            return {"entry": self._record("question", text, answer, source), "counted": True, "repeat": False}

    def guess(self, text, source="text"):
        with self._lock:
            self._require_playing()
            text = clean_text(text)
            if mentions(text, self.item["aliases"]):
                return {"entry": self._record("guess", text, "correct", source), "counted": True, "repeat": False}
            return {"entry": self._record("guess", text, "no", source), "counted": True, "repeat": False}

    def give_up(self):
        with self._lock:
            self._require_playing()
            self.status = "lost"

    def public(self):
        """چیزی که به مرورگر می‌رسد. تا پایان بازی هیچ نشانی از چیز مخفی (جز دسته) ندارد."""
        data = {"status": self.status, "category": self.item["category"], "limit": self.limit, "asked": len(self.history),
                "remaining": self.remaining, "history": [dict(h) for h in self.history]}
        if self.status != "playing":
            data.update(won=self.status == "won", secret=self.item["name"], facts=list(self.item["facts"]))
        return data


class GameStore:
    """بازی‌های در جریان، در حافظه، با زمان انقضا و سقف تعداد (مثل GameStore جلسه‌های قبل)."""

    def __init__(self, items, answerer, chooser=None, clock=time.monotonic, ttl=3600, max_games=256):
        self.items, self.answerer, self.clock, self.ttl, self.max_games = items, answerer, clock, ttl, max_games
        self.chooser = chooser or self._fresh_pick
        self._recent, self._games, self._lock = [], {}, threading.Lock()

    def _fresh_pick(self, options):
        """تصادفی، ولی نه از چند مورد اخیر (نصف دسته)؛ تا «فرودگاه» پشت‌سرهم نیاید. shortcut: حافظه‌ی مشترک همه‌ی بازیکن‌هاست."""
        keep = len(options) // 2
        fresh = [o for o in options if o["name"] not in self._recent[-keep:]] if keep else options
        pick = fresh[secrets.randbelow(len(fresh))]
        self._recent.append(pick["name"])
        del self._recent[:-40]
        return pick

    def create(self, category=None):
        pool = [i for i in self.items if category in (None, i["category"])]
        if not pool:
            raise GameError("این دسته وجود ندارد.", 400, "bad_category")
        with self._lock:
            now = self.clock()
            for key in [k for k, (_, t) in self._games.items() if now - t > self.ttl]:
                del self._games[key]
            if len(self._games) >= self.max_games:
                raise GameError("الان بازی‌های زیادی در جریان است؛ کمی بعد دوباره امتحان کنید.", 429, "busy")
            game_id = secrets.token_urlsafe(12)
            self._games[game_id] = (Game(self.chooser(pool), self.answerer), now)
        return game_id

    def get(self, game_id):
        with self._lock:
            entry = self._games.get(game_id)
            if entry is None:
                return None
            self._games[game_id] = (entry[0], self.clock())
            return entry[0]
