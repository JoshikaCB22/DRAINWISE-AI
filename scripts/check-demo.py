"""Smoke test the self-contained demo with all network requests disabled."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    for width in (1280, 390):
        page = browser.new_page(viewport=dict(width=width, height=860), reduced_motion="reduce")
        page.set_default_timeout(10000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda req: errors.append(req.url) if req.url.startswith("http") else None)
        page.context.set_offline(True)
        page.goto((root/"dist/Drainwise-demo.html").as_uri())
        page.get_by_text("Start demo", exact=False).click()
        page.get_by_text("2,811", exact=True).wait_for()
        page.get_by_text("Next", exact=True).click()
        page.get_by_text("XGBoost", exact=False).first.wait_for()
        page.get_by_text("Next", exact=True).click()
        page.get_by_label("Demo storm minute").press("End")
        page.get_by_text("Minute 60", exact=False).wait_for()
        if os.getenv("CAPTURE_DEMO") and width == 1280:
            (root/"screenshots").mkdir(exist_ok=True)
            page.locator("dialog").screenshot(path=root/"screenshots/replay.png")
        page.get_by_text("Next", exact=True).click()
        page.locator(".tourRow.chosen").get_by_text("₹12,000").wait_for()
        if os.getenv("CAPTURE_DEMO") and width == 1280:
            page.locator("dialog").screenshot(path=root/"screenshots/repairs.png")
        assert page.locator("dialog").evaluate("d=>d.scrollWidth<=d.clientWidth")
        page.keyboard.press("Escape")
        page.locator("dialog").wait_for(state="detached")
        assert not errors, errors
        print(width, "offline demo passed", flush=True)
        page.close()
    browser.close()
