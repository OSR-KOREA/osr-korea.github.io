"""OSR visitor-critical journeys using isolated local Chromium; no production writes.
Run from repository root: python tools/qa-public-journeys.py
"""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent.parent
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}"


def isolate(route):
    if route.request.url.startswith(base + "/"):
        route.continue_()
    elif route.request.url.startswith("https://syohgtdbntagcrazvrda.supabase.co/"):
        # Simulated public empty data, not the connected operational database.
        route.fulfill(status=200, content_type="application/json", body="[]")
    else:
        route.abort()


def wait_page(page, path):
    response = page.goto(base + path, wait_until="domcontentloaded")
    assert response and response.status == 200, f"Page load failed: {path}"
    expect(page.locator("#main")).to_be_visible()


def test_keyboard(page, width):
    wait_page(page, "/")
    page.keyboard.press("Tab")
    expect(page.locator(".osr-skip")).to_be_focused()
    page.keyboard.press("Enter")
    assert page.url.endswith("/#main"), f"Skip link failed: {width}"
    expect(page.locator("#main")).to_be_focused()

    if width <= 980:
        toggle = page.locator(".osr-menu-toggle")
        expect(toggle).to_be_visible()
        toggle.click()
        expect(toggle).to_have_attribute("aria-expanded", "true")

        first = page.locator("#osr-site-menu details.osr-submenu").first
        first.locator("summary").click()
        expect(first).to_have_attribute("open", "")
        page.keyboard.press("Escape")
        expect(first).not_to_have_attribute("open", "")
        expect(first.locator("summary")).to_be_focused()
        page.keyboard.press("Escape")
        expect(toggle).to_have_attribute("aria-expanded", "false")
        expect(toggle).to_be_focused()

        toggle.click()
        second = page.locator("#osr-site-menu details.osr-submenu").last
        second.locator("summary").click()
        second.locator("a[href='/contact/']").click()
        assert page.url.endswith("/contact/"), f"Mobile contact navigation failed: {width}"
        expect(page.locator("#main h1")).to_contain_text("문의")
    else:
        first = page.locator("#osr-site-menu details.osr-submenu").first
        first.locator("summary").click()
        expect(first).to_have_attribute("open", "")
        second = page.locator("#osr-site-menu details.osr-submenu").last
        second.locator("summary").click()
        expect(first).not_to_have_attribute("open", "")
        expect(second).to_have_attribute("open", "")
        page.keyboard.press("Escape")
        expect(second).not_to_have_attribute("open", "")
        expect(second.locator("summary")).to_be_focused()

    print(f"PASS keyboard skip and responsive menu navigation {width}", flush=True)


def test_contact(page, width):
    wait_page(page, "/contact/")
    # The personal-data collection form remains inactive until a separate approval.
    assert page.locator("#contact-form").is_hidden()
    assert page.locator("#contact-fields").get_attribute("disabled") is not None
    recipient = page.locator("#contact-address").input_value()
    assert "@" in recipient and recipient.endswith(".com")
    gmail = page.locator("#contact-gmail")
    assert recipient in __import__("urllib.parse", fromlist=["unquote"]).unquote(gmail.get_attribute("href"))
    assert page.locator("#contact-email").get_attribute("href").startswith("mailto:" + recipient)
    page.evaluate("""() => {
      window.__testCopied = '';
      Object.defineProperty(navigator, 'clipboard', {
        configurable:true, value:{writeText: async text => {window.__testCopied = text}}
      });
    }""")
    page.locator("#copy-email").click()
    expect(page.locator("#email-copy-status")).to_contain_text("복사했습니다")
    assert page.evaluate("window.__testCopied") == recipient
    assert page.locator("#contact-naver").get_attribute("target") == "_blank"
    assert "noopener" in page.locator("#contact-naver").get_attribute("rel")
    print(f"PASS email handoff, clipboard and disabled collection form {width}", flush=True)


def test_search(page, width):
    wait_page(page, "/search/")
    form = page.locator("#portal-search")
    form.locator("input[name=q]").fill("재난복지")
    form.locator("button[type=submit]").click()
    expect(page.locator("#portal-search-status")).to_contain_text("검색 결과")
    expect(page.locator("#portal-search-results a[href='/projects/']")).to_be_visible()
    page.locator("#portal-search-results a[href='/projects/']").click()
    expect(page.locator("#main h1")).to_be_visible()
    assert page.url.endswith("/projects/")

    wait_page(page, "/search/?q=2022%20기후재난")
    expect(page.locator("#portal-search-results a[href='/library/#climate-2022']")).to_be_visible()
    print(f"PASS integrated search to projects and library {width}", flush=True)


def test_faq_and_footer(page, width):
    wait_page(page, "/faq/")
    details = page.locator("main details.portal-card")
    assert details.count() >= 5
    details.first.locator("summary").click()
    expect(details.first).to_have_attribute("open", "")
    details.first.locator("summary").click()
    expect(details.first).not_to_have_attribute("open", "")
    # Public footer link should move to the email contact panel, not a disabled form.
    page.locator("footer a.osr-contact-email").click()
    assert page.url.endswith("/contact/#email-inquiry")
    expect(page.locator("#email-inquiry")).to_be_visible()
    assert page.locator("#contact-form").is_hidden()
    print(f"PASS FAQ and public contact footer navigation {width}", flush=True)


try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (320, 390, 1440):
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.route("**/*", isolate)
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            test_keyboard(page, width)
            test_contact(page, width)
            test_search(page, width)
            test_faq_and_footer(page, width)
            assert not errors, f"Browser JS exceptions at {width}: {errors}"
            page.close()
        browser.close()
    print("PASS 12 visitor journey groups across 320px/390px/1440px", flush=True)
finally:
    server.shutdown()
