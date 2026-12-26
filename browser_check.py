"""Exercise the local artifact in an isolated browser context with networking disabled."""

import csv
import itertools
import os
import sys

from playwright.sync_api import expect, sync_playwright

from acquire import ROOT
from report import DAYS, load_rows


def check():
    rows = load_rows()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("LAB_BROWSER", "msedge"), headless=True)
        page = browser.new_page(viewport={"width": 1360, "height": 920}, offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto((ROOT / "dashboard.html").as_uri())
        summary = page.get_by_role("region", name="Results")
        expect(summary).to_contain_text("46.90%")
        print(summary.inner_text())
        if "--capture" in sys.argv:
            page.screenshot(path=ROOT / "preview.png")
        for d, matched, omit in itertools.product(DAYS, (False, True), (False, True)):
            page.get_by_role("button", name=f"{d} days", exact=True).click()
            page.get_by_role("combobox").select_option("matched" if matched else "available")
            page.get_by_role("checkbox").set_checked(omit)
            subset = [r for r in rows[int(omit) :] if (180 if matched else d) in r]
            buyers = sum(r["buyers"] for r in subset)
            repeat = sum(r[d] for r in subset)
            expect(summary).to_contain_text(f"{repeat / buyers:.2%}")
            expect(summary).to_contain_text(f"{buyers:,}")
            expect(page.locator("tbody tr")).to_have_count(len(subset))
        with page.expect_download() as downloaded:
            page.get_by_role("button", name="Export selection").click()
        with downloaded.value.path().open() as f:
            result = list(csv.DictReader(f))
        assert len(result) == len(subset) and sum(int(r["repeaters"]) for r in result) == repeat
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        print("16 selections, CSV download and mobile width passed")
        browser.close()


if __name__ == "__main__":
    check()
