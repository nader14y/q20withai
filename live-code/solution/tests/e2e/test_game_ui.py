from playwright.sync_api import expect


def start(page):
    page.goto(page.base_url + "/")
    page.click("#new-game")
    expect(page.locator("#play")).to_be_visible()


def test_a_typed_round_to_victory(page):
    page.goto(page.base_url + "/")
    expect(page.locator("html")).to_have_attribute("dir", "rtl")
    start(page)
    expect(page.locator("#meter i")).to_have_count(20)
    page.fill("#text", "آیا چهار پا دارد؟")
    page.click("#send")
    expect(page.locator(".entry")).to_have_count(1)
    expect(page.locator(".entry .answer.ans-yes")).to_have_text("بله")
    expect(page.locator("#meter i[data-used='1']")).to_have_count(1)
    page.fill("#text", "آیا چهار پا دارد؟")                                   # تکراری: کم نمی‌شود
    page.click("#send")
    expect(page.locator("#note")).to_contain_text("از ۲۰ پرسش کم نشد")
    expect(page.locator(".entry")).to_have_count(1)
    page.fill("#text", "گربه")
    page.get_by_text("حدس نهایی").click()                                     # دکمه‌ی قطعه‌ای؛ رادیوی واقعی پشتش است
    expect(page.locator('input[name=mode][value=guess]')).to_be_checked()
    page.click("#send")
    expect(page.locator("#end")).to_be_visible()
    expect(page.locator("#end-secret")).to_have_text("گربه")
    expect(page.locator("#end-title")).to_contain_text("برنده")
    assert page.problems == []


def test_voice_fills_the_text_for_review_and_marks_the_entry_as_voice(page):
    start(page)
    expect(page.locator("#mic")).to_be_enabled()
    page.click("#mic")
    expect(page.locator("#text")).to_have_value("آیا چهار پا دارد؟")        # قبل از ارسال، متن قابل ویرایش است
    expect(page.locator(".entry")).to_have_count(0)                         # خودکار نفرستاده
    page.click("#send")
    expect(page.locator(".entry .mic-badge")).to_have_count(1)
    assert page.problems == []


def test_auto_send_submits_what_was_heard(page):
    start(page)
    page.locator(".opts summary").click()                                   # گزینه‌ها داخل بخش بازشونده‌اند
    page.locator("#auto-send").check()
    page.click("#mic")
    expect(page.locator(".entry")).to_have_count(1)
    assert page.problems == []


def test_editing_after_voice_counts_as_typed(page):
    start(page)
    page.click("#mic")
    expect(page.locator("#text")).to_have_value("آیا چهار پا دارد؟")
    page.fill("#text", "آیا پرنده است؟")
    page.click("#send")
    expect(page.locator(".entry .mic-badge")).to_have_count(0)
    expect(page.locator(".entry .answer.ans-no")).to_have_count(1)


def test_browser_without_speech_recognition_falls_back_to_typing(page_without_voice):
    page = page_without_voice
    start(page)
    expect(page.locator("#mic")).to_be_disabled()
    expect(page.locator("#voice-hint")).to_contain_text("تشخیص گفتار ندارد")
    page.fill("#text", "آیا پرنده است؟")
    page.click("#send")
    expect(page.locator(".entry")).to_have_count(1)
    assert page.problems == []


def test_user_text_is_never_rendered_as_html(page):
    start(page)
    page.fill("#text", "<img src=x onerror=window.__x=1> آیا است؟")
    page.click("#send")
    expect(page.locator(".entry .bubble")).to_contain_text("<img src=x")
    assert page.evaluate("window.__x") is None and page.locator(".bubble img").count() == 0


def test_give_up_reveals_secret_and_play_again_returns_to_start(page):
    start(page)
    page.click("#giveup")
    expect(page.locator("#end-secret")).to_have_text("گربه")
    page.click("#again")
    expect(page.locator("#start")).to_be_visible()


def test_page_works_on_a_phone(page):
    page.set_viewport_size({"width": 375, "height": 812})
    start(page)
    page.fill("#text", "آیا چهار پا دارد؟")
    page.click("#send")
    assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 1
    assert page.problems == []


def test_motion_layer_loads_locally_and_the_game_works_with_reduced_motion(browser, base_url):
    context = browser.new_context(locale="fa-IR", reduced_motion="reduce")
    page = context.new_page()
    problems = []
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("request", lambda r: not r.url.startswith((base_url, "data:", "blob:")) and problems.append(r.url))
    page.goto(base_url + "/")
    page.click("#new-game")
    page.fill("#text", "آیا چهار پا دارد؟")
    page.click("#send")
    expect(page.locator(".entry .answer")).to_have_text("بله")
    expect(page.locator("#ring-num")).to_have_text("۱۹")
    assert page.evaluate("typeof window.gsap") == "object" and page.evaluate("Boolean(window.FX && window.FX.ready)")
    assert problems == []
    context.close()


def test_the_3d_background_and_animations_run_without_errors(page):
    page.goto(page.base_url + "/")
    expect(page.locator("#fx")).to_be_visible()
    for chip in page.locator(".chip").all():                                  # ورودی GSAP نباید عنصری را نیمه‌شفاف جا بگذارد
        expect(chip).to_have_css("opacity", "1", timeout=8000)
    start(page)
    page.fill("#text", "آیا چهار پا دارد؟")
    page.click("#send")
    expect(page.locator("#ring-num")).to_have_text("۱۹", timeout=3000)       # شمارنده‌ی GSAP به مقدار پایانی می‌رسد
    expect(page.locator(".entry .answer")).to_have_text("بله")
    expect(page.locator(".entry")).to_have_css("opacity", "1", timeout=4000)
    expect(page.locator(".entry .answer")).to_have_css("opacity", "1")
    assert page.evaluate("Boolean(window.FX && window.FX.ready)")
    assert page.problems == []


def test_the_local_persian_font_is_loaded(page):
    page.goto(page.base_url + "/")
    page.wait_for_function("document.fonts.status === 'loaded'")
    assert page.evaluate("document.fonts.check('16px Vazirmatn', 'گربه')")
    assert page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').length") >= 2
    assert page.problems == []                                                # فونت از خود سرور آمد، نه بیرون
