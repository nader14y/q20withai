"""نرمال‌سازی متن فارسی: حروف عربی، اعداد، نیم‌فاصله و نشانه‌ها را یکسان می‌کند تا «گربه‌ی» و «گربهٔ» و «گربه» یکی حساب شوند."""

import re
import unicodedata

_MAP = str.maketrans({"ي": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "ٱ": "ا", "ؤ": "و",
                      **{c: str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}, **{c: str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}})
_INVISIBLE = re.compile("[ً-ٰٟ‌‍‎‏ـ]")       # اعراب، نیم‌فاصله، کشیده، علامت جهت
_PUNCT = re.compile(r"[^\w\s]")
SUFFIXES = {"ها", "های", "ای", "را"}      # «گربه‌ها»، «گربه‌ای» هنوز همان کلمه‌اند؛ ولی «ماهی» برای «ماه» نیست


def norm(text):
    text = unicodedata.normalize("NFKC", str(text)).translate(_MAP)
    text = _PUNCT.sub(" ", _INVISIBLE.sub("", text).lower())
    return " ".join(text.split())


def mentions(text, aliases):
    """آیا متن یکی از نام‌ها را (به‌عنوان یک کلمه‌ی کامل) می‌گوید؟ زیررشته‌ی اتفاقی حساب نمی‌شود."""
    text = re.sub(r"‌ی(?!\w)", "‌ای", str(text))   # «گربه‌ی کوچک» (با نیم‌فاصله) = اضافه؛ ولی «ماهی» بدون نیم‌فاصله اسم دیگری است
    padded = f" {norm(text)} "
    tokens = padded.split()
    for alias in map(norm, aliases):
        if " " in alias:
            if f" {alias} " in padded:
                return True
        elif any(t == alias or (t.startswith(alias) and t[len(alias):] in SUFFIXES) for t in tokens):
            return True
    return False
