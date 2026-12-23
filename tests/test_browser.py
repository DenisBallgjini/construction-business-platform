from contextlib import contextmanager
from threading import Thread

import pytest
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server


@contextmanager
def live(app):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


@pytest.mark.parametrize("width", [390, 1366])
def test_journey(app, width):
    app.config["WTF_CSRF_ENABLED"] = True
    errors = []
    with live(app) as url, sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": 850})
        page.set_default_timeout(4000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)

        def fits():
            # Navigation can finish before the stylesheet is applied.
            page.wait_for_load_state("load")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url

        page.goto(url)
        fits()
        if width < 900:
            page.click(".menu")
        page.click('nav a[href="/portfolio"]')
        fits()
        page.click("text=Kitchens")
        page.locator(".card").first.click()
        fits()
        page.locator(".gallery a").first.click()
        page.keyboard.press("ArrowRight")
        assert page.locator("dialog img").get_attribute("src").endswith("/2.webp")
        page.keyboard.press("Escape")
        page.click("text=Ask about similar work")
        fits()
        page.fill("[name=location]", "London")
        page.select_option("[name=budget]", "Undecided")
        page.fill("[name=details]", "Demo kitchen")
        page.click("#next")
        page.click("#back")
        page.click("#next")
        page.fill("[name=name]", "Demo Visitor")
        page.fill("[name=email]", "visitor@example.org")
        page.click("text=Send enquiry")
        page.wait_for_url("**/thanks")
        page.goto(url + "/admin")
        page.fill("[name=password]", "fictional-test")
        page.click("button.btn")
        page.click("summary")
        fits()
        page.select_option("details select", "Quoted")
        page.fill("textarea", "Follow up")
        page.click("text=Save changes")
        assert "Quoted" in page.inner_text("summary")
        page.click("text=Add project")
        page.fill("[name=title]", "Test project")
        page.fill("[name=location]", "London")
        page.fill("textarea[name=description]", "Sample")
        page.set_input_files("[type=file]", "static/photos/1.webp")
        page.fill("[name=alt]", "Landing")
        page.click("text=Save project")
        page.wait_for_selector("text=Test project")
        assert not errors, errors
        browser.close()
