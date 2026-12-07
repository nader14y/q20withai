"""تست‌های مرورگری: سرور واقعی روی پورت آزاد + Google Chrome نصب‌شده. بدون Playwright/Chrome خودکار skip می‌شوند.
میکروفون واقعی در تست نیست؛ یک SpeechRecognition جعلی تزریق می‌شود (فقط مسیر کد را می‌سنجد، نه کیفیت تشخیص گفتار)."""
import threading

import pytest

sync_api = pytest.importorskip("playwright.sync_api", reason="pip install -r requirements-e2e.txt")

from werkzeug.serving import make_server

from answerer import KeywordAnswerer
from helpers import CAT
from web import create_app

FAKE_SPEECH = """
window.SpeechRecognition = class {
  start() { this.onstart && this.onstart(); setTimeout(() => {
      const text = window.__heard || 'آیا چهار پا دارد؟';
      this.onresult && this.onresult({ resultIndex: 0, results: [Object.assign([{ transcript: text }], { isFinal: true })] });
      this.onend && this.onend(); }, 50); }
  stop() { this.onend && this.onend(); }
};
"""


@pytest.fixture(scope="session")
def base_url():
    app = create_app({"TESTING": True, "SECRET_KEY": "e2e", "ITEMS": [CAT], "CHOOSER": lambda pool: pool[0], "ANSWERER": KeywordAnswerer()})
    server = make_server("127.0.0.1", 0, app)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_api.sync_playwright() as playwright:
        try:
            instance = playwright.chromium.launch(channel="chrome", headless=True)
        except Exception as error:
            pytest.skip(f"Google Chrome پیدا نشد: {str(error)[:80]}")
        yield instance
        instance.close()


def make_page(browser, base_url, speech):
    context = browser.new_context(locale="fa-IR")
    page = context.new_page()
    page.problems = []
    page.on("pageerror", lambda error: page.problems.append(f"خطای جاوااسکریپت: {error}"))
    page.on("console", lambda msg: msg.type == "error" and page.problems.append(f"کنسول: {msg.text}"))
    page.on("request", lambda request: not request.url.startswith((base_url, "data:", "blob:"))
            and page.problems.append(f"درخواست بیرونی: {request.url}"))
    # Chrome خودش webkitSpeechRecognition دارد؛ برای «مرورگر بدون گفتار» هر دو را برمی‌داریم، وگرنه جعلی را می‌گذاریم
    page.add_init_script(FAKE_SPEECH + "window.webkitSpeechRecognition = window.SpeechRecognition;" if speech else
                         "window.SpeechRecognition = undefined; window.webkitSpeechRecognition = undefined;")
    page.base_url, page.context_ref = base_url, context
    return page


@pytest.fixture
def page(browser, base_url):
    page = make_page(browser, base_url, speech=True)
    yield page
    page.context_ref.close()


@pytest.fixture
def page_without_voice(browser, base_url):
    page = make_page(browser, base_url, speech=False)
    yield page
    page.context_ref.close()
