from textnorm import mentions, norm


def test_norm_unifies_arabic_letters_digits_zwnj_and_punctuation():
    assert norm("كَربه؟") == norm("کربه") == "کربه"
    assert norm("می‌خورد!") == norm("میخورد")
    assert norm("٣ پا") == norm("3 پا")


def test_mentions_is_whole_word_with_persian_suffixes():
    assert mentions("آیا گربه است؟", ["گربه"])
    assert mentions("گربه‌ای است؟", ["گربه"]) and mentions("گربه‌ها را دوست دارم", ["گربه"])
    assert not mentions("ماهی است؟", ["ماه"])                  # «ماهی» اسم دیگری است
    assert not mentions("آیا زنده است؟", ["گربه"])


def test_ezafe_with_zwnj_counts_but_plain_yaa_does_not():
    assert mentions("گربه‌ی کوچک است", ["گربه"]) and not mentions("ماهی کوچک است", ["ماه"])
