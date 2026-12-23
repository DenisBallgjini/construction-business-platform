"""Reproduce the local public-page accessibility and transfer checks."""

import logging
from pathlib import Path

import axe_playwright_python
from playwright.sync_api import sync_playwright

from preview import app
from tests.test_browser import live


def audit():
    axe = Path(axe_playwright_python.__file__).with_name("axe.min.js")
    failed = False
    with live(app) as url, sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in [390, 1366]:
            page = browser.new_page(viewport={"width": width, "height": 844})
            for path in ["/", "/portfolio", "/portfolio/1", "/about", "/contact", "/thanks"]:
                page.goto(url + path)
                page.evaluate(axe.read_text())
                result = page.evaluate("""async () => {
                const results = await axe.run(document);
                return {violations:results.violations.map(v=>[v.id,v.nodes.map(n=>n.target)]),
                overflow:document.documentElement.scrollWidth>innerWidth,
                bytes:performance.getEntriesByType('resource').reduce((n,r)=>n+r.transferSize,0)+performance.getEntriesByType('navigation')[0].transferSize}
                }""")
                print(width, path, result, flush=True)
                failed |= bool(result["violations"] or result["overflow"])
            page.close()
        browser.close()
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    audit()
