"""Exercise the local artifact in an isolated browser context with networking disabled."""

import csv
import itertools
import os
import sys

from playwright.sync_api import expect, sync_playwright

from acquire import ROOT
from report import DAYS, load_rows
from survival import load_curve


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
            page.locator("#sample").select_option("matched" if matched else "available")
            page.get_by_role("checkbox").set_checked(omit)
            subset = [r for r in rows[int(omit) :] if (180 if matched else d) in r]
            buyers = sum(r["buyers"] for r in subset)
            repeat = sum(r[d] for r in subset)
            expect(summary).to_contain_text(f"{repeat / buyers:.2%}")
            expect(summary).to_contain_text(f"{buyers:,}")
            expect(page.locator("#grid tr")).to_have_count(len(subset))
        with page.expect_download() as downloaded:
            page.get_by_role("button", name="Export selection").click()
        with downloaded.value.path().open() as f:
            result = list(csv.DictReader(f))
        assert len(result) == len(subset) and sum(int(r["repeaters"]) for r in result) == repeat
        page.get_by_text("Filter entry months", exact=True).click()
        page.get_by_role("button", name="90 days", exact=True).click()
        page.locator("#fromMonth").select_option("2010-03-01")
        page.locator("#toMonth").select_option("2010-03-01")
        expect(summary).to_contain_text("44.02%")
        expect(page.locator("#grid tr")).to_have_count(1)
        page.locator("#fromMonth").select_option("2011-02-01")
        expect(page.locator("#empty")).to_be_visible()
        expect(page.locator("#download")).to_be_disabled()
        page.get_by_role("button", name="Reset filters").click()
        expect(summary).to_contain_text("46.90%")
        page.get_by_text("Filter entry months", exact=True).click()
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_role("button", name="Time to repeat").click()
        timing = page.get_by_role("region", name="Timing results")
        expect(timing).to_contain_text("12.98%")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width": 1360, "height": 980})
        page.evaluate("window.scrollTo(0,0)")
        if "--capture" in sys.argv:
            page.screenshot(path=ROOT / "timing.png")
        curve = load_curve(rows)
        for row in curve:
            page.get_by_role("button", name=f"Day {row['start_day']}", exact=True).click()
            expect(timing).to_contain_text(f"{row['km_next_30']:.2%}")
            expect(timing).to_contain_text(f"{row['at_risk']:,}")
            expect(page.locator("#fixedCheck")).to_contain_text(
                f"{row['matched_events'] / row['matched_at_risk']:.2%}"
            )
        with page.expect_download() as downloaded:
            page.get_by_role("button", name="Export intervals").click()
        with downloaded.value.path().open() as f:
            assert list(csv.DictReader(f)) == [{k: str(v) for k, v in r.items()} for r in curve]
        page.get_by_role("button", name="Cohort rates").click()
        expect(summary).to_be_visible()
        assert not errors, errors
        print("16 cohort selections, 6 landmarks, two CSV downloads and mobile widths passed")
        browser.close()


if __name__ == "__main__":
    check()
