"""Record a local walkthrough using a disposable database."""

import logging
import secrets
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

from business import create_app
from tests.test_browser import live


def record(folder):
    app = create_app(
        {
            "UPLOAD_DIR": folder / "photos",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(folder / "demo.sqlite"),
            "DEMO": True,
            "SESSION_COOKIE_SECURE": False,
        }
    )
    runner = app.test_cli_runner()
    key = secrets.token_urlsafe(24)
    for cmd in ["upgrade", "seed", "set-admin"]:
        result = runner.invoke(args=[cmd], input=f"{key}\n{key}\n")
        if result.exception:
            raise result.exception
    with live(app) as url, sync_playwright() as pw:
        browser = pw.chromium.launch()
        size = {"width": 1366, "height": 840}
        ctx = browser.new_context(
            viewport=size, record_video_dir=folder, record_video_size=size
        )
        p = ctx.new_page()
        p.set_default_timeout(6000)

        def pause(seconds=1.6):
            p.wait_for_timeout(seconds * 1000)

        def scroll(y):
            p.evaluate('y=>window.scrollTo({top:y,behavior:"smooth"})', y)
            pause(2)

        p.goto(url)
        p.screenshot(path="docs/home.png")
        pause(2)
        scroll(670)
        p.click("text=All projects")
        pause()
        p.click("text=Kitchens")
        pause()
        p.locator(".card").first.click()
        pause()
        p.locator(".gallery a").first.click()
        pause()
        p.keyboard.press("ArrowRight")
        pause()
        p.keyboard.press("Escape")
        p.click("text=Ask about similar work")
        pause()
        p.locator("[name=location]").press_sequentially("London NW3", delay=65)
        p.select_option("[name=budget]", index=3)
        p.locator("[name=details]").press_sequentially(
            "Open kitchen with a compact island.", delay=45
        )
        pause(1)
        p.click("#next")
        p.fill("[name=name]", "Alex Example")
        p.fill("[name=email]", "alex@example.org")
        pause()
        p.click("text=Send enquiry")
        pause()
        p.goto(url + "/admin")
        p.fill("[name=password]", key)
        p.click("button.btn")
        p.click("summary")
        scroll(220)
        p.select_option("details select", "In review")
        p.fill("textarea", "Review kitchen layout and access.")
        p.screenshot(path="docs/dashboard.png")
        pause()
        p.click("text=Save changes")
        pause()
        p.click("text=Manage projects")
        pause()
        p.locator("#projects .service").first.click()
        pause()
        p.goto(url)
        pause()
        video = p.video
        ctx.close()
        browser.close()
        subprocess.run(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(video.path()),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "22",
                "-movflags",
                "+faststart",
                "docs/demo.mp4",
            ],
            check=True,
        )


if __name__ == "__main__":
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    with tempfile.TemporaryDirectory() as temp:
        record(Path(temp))
