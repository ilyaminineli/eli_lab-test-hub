#!/usr/bin/env python3
"""Browser smoke test for the ELI_LAB motion preview."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "index.html"
EXPECTED = ["lock", "trace", "phase", "drift", "orbit", "comet", "raster", "fragment", "cascade"]

def main():
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(PAGE.as_uri(), wait_until="domcontentloaded")
        page.locator('[data-tool-tab="logo"]').click()
        buttons = page.locator(".mode-btn")
        assert buttons.count() == len(EXPECTED), f"Expected {len(EXPECTED)} mode buttons, got {buttons.count()}"
        for mode in EXPECTED:
            button = page.locator(f'.mode-btn[data-mode="{mode}"]')
            assert button.count() == 1, f"Missing preview button for {mode}"
            button.click()
            assert page.locator("#stage").get_attribute("data-mode") == mode
            assert button.get_attribute("aria-pressed") == "true"
        assert not errors, "Browser JavaScript errors: " + " | ".join(errors)
        browser.close()
    print("preview verified: " + ", ".join(EXPECTED))

if __name__ == "__main__":
    main()
