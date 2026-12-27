"""Prepare an allow-listed preview and test it on a transient loopback port."""

import argparse
import json
import os
import shutil
import subprocess
import threading
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

from acquire import ROOT
from evidence import BASE

SITE = (
    "dashboard.html",
    "sitemap.xml",
    "preview.png",
    "windows.csv",
    "survival.csv",
    "quality.json",
    "behavior.json",
    "backtest.json",
    "source.json",
)
PREFIX = urlparse(BASE).path.strip("/")
WIDTHS = (320, 390, 768, 1024, 1440, 1920)


def bundle(folder):
    folder.mkdir(exist_ok=True, parents=True)
    if any(p.name not in {*SITE[1:], "index.html"} or p.is_symlink() for p in folder.iterdir()):
        raise ValueError("Unexpected files in review folder")
    for name in SITE:
        shutil.copyfile(ROOT / name, folder / ("index.html" if name == "dashboard.html" else name))


class Quiet(SimpleHTTPRequestHandler):
    def handle(self):
        try:
            super().handle()
        except (ConnectionResetError, BrokenPipeError):
            # Chromium can cancel a speculative connection on context shutdown.
            return

    def log_message(self, *args):
        pass


@contextmanager
def preview():
    with TemporaryDirectory(dir=ROOT) as temp:
        bundle(Path(temp) / PREFIX)
        handler = partial(Quiet, directory=temp)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                yield f"http://127.0.0.1:{server.server_port}/{PREFIX}/"
            finally:
                server.shutdown()
                thread.join()


def run_browser(url, axe):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("LAB_BROWSER", "msedge"))
        nojs = browser.new_page(java_script_enabled=False)
        nojs.goto(url)
        expect(nojs.locator('link[rel="canonical"]')).to_have_attribute("href", BASE)
        expect(nojs.locator('meta[property="og:url"]')).to_have_attribute("content", BASE)
        schema = json.loads(nojs.locator('script[type="application/ld+json"]').text_content())
        dataset = schema["mainEntity"]
        assert schema["url"] == BASE and dataset["@type"] == "Dataset"
        assert dataset["distribution"]["contentUrl"] == BASE + "windows.csv"
        assert nojs.request.get(url + "windows.csv").body() == (ROOT / "windows.csv").read_bytes()
        expect(nojs.get_by_role("heading", level=1)).to_have_count(1)
        expect(nojs.locator("#evidence")).to_contain_text("46.90%")
        expect(nojs.locator("#decision")).to_contain_text("22.91%")
        nojs.locator("#reference summary").click()
        expect(nojs.locator("#reference tbody tr")).to_have_count(21)
        nojs.locator("#customer-mix summary").click()
        expect(nojs.locator("#customer-mix tbody tr")).to_have_count(12)
        nojs.close()
        page = browser.new_page(reduced_motion="reduce")
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        page.keyboard.press("Tab")
        expect(page.get_by_text("Skip to analysis")).to_be_focused()
        page.keyboard.press("Enter")
        page.keyboard.press("Tab")
        expect(page.locator("#overviewBtn")).to_be_focused()
        for anchor in page.locator("a[href]").all():
            href = anchor.get_attribute("href")
            if href.startswith("#"):
                expect(page.locator(href)).to_have_count(1)
            elif not href.startswith("https://"):
                assert page.request.get(url + href).ok, href
        findings = []
        if axe:
            page.add_script_tag(path=str(ROOT / "qa/node_modules/axe-core/axe.min.js"))
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 920})
            for key in ("overview", "timing"):
                page.locator("#" + key + "Btn").click()
                expect(page.locator("#" + key)).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                    width,
                    key,
                )
                if axe and width in (320, 1440):
                    result = page.evaluate(
                        """async () => (await axe.run(document, {runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})).violations.map(v=>[v.id,v.nodes.slice(0,3).map(n=>n.target.join(' '))])"""
                    )
                    if result:
                        findings.append((width, key, result))
        assert not errors, errors
        print(
            "No JS, skip link, downloads and both views at widths:",
            WIDTHS,
            "Edge/Chromium",
            browser.version,
        )
        browser.close()
        if findings:
            raise AssertionError(findings)
        if axe:
            print("axe: no automated WCAG A/AA violations in four tested states")


def lighthouse(url, run):
    chrome = Path(os.environ["ProgramFiles"]) / "Google/Chrome/Application/chrome.exe"
    lab = ROOT / "data" / "audit"
    lab.mkdir(exist_ok=True, parents=True)
    for mode in ("mobile", "desktop"):
        dest = lab / (mode + str(run) + ".json")
        cmd = [
            "node",
            str(ROOT / "qa/node_modules/lighthouse/cli/index.js"),
            url,
            "--quiet",
            "--chrome-flags=--headless=new --no-first-run --disable-extensions",
            "--only-categories=performance,accessibility,best-practices,seo",
            "--output=json",
            f"--output-path={dest}",
        ]
        if mode == "desktop":
            cmd.append("--preset=desktop")
        subprocess.run(
            cmd,
            env={**os.environ, "CHROME_PATH": str(chrome), "TEMP": str(lab), "TMP": str(lab)},
            check=True,
            timeout=110,
        )
        report = json.loads(dest.read_text(encoding="utf8"))
        print(mode, report["lighthouseVersion"], report["environment"]["hostUserAgent"])
        print({k: c["score"] for k, c in report["categories"].items()})
        print(
            {
                key: report["audits"][key].get("numericValue")
                for key in (
                    "largest-contentful-paint",
                    "cumulative-layout-shift",
                    "total-blocking-time",
                )
            }
        )
        print("Failed audit IDs:", [k for k, v in report["audits"].items() if v["score"] == 0][:20])


def check_budgets(runs):
    for mode in ("mobile", "desktop"):
        reports = [
            json.loads((ROOT / f"data/audit/{mode}{i}.json").read_text(encoding="utf8"))
            for i in range(1, runs + 1)
        ]
        for category in ("performance", "accessibility", "best-practices", "seo"):
            score = median(r["categories"][category]["score"] for r in reports)
            if score < 0.95:
                raise ValueError(f"{mode} {category}: {score} below 0.95")
        for metric, limit in {
            "largest-contentful-paint": 2500,
            "total-blocking-time": 200,
            "cumulative-layout-shift": 0.1,
        }.items():
            value = median(r["audits"][metric]["numericValue"] for r in reports)
            if value > limit:
                raise ValueError(f"{mode} {metric}: {value} exceeds {limit}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--axe", action="store_true")
    parser.add_argument("--lighthouse", action="store_true")
    parser.add_argument("--bundle", action="store_true")
    parser.add_argument("--runs", type=int, choices=(1, 3, 5), default=1)
    args = parser.parse_args()
    with preview() as url:
        run_browser(url, args.axe)
        if args.lighthouse:
            for run in range(1, args.runs + 1):
                lighthouse(url, run)
            check_budgets(args.runs)
    if args.bundle:
        bundle(ROOT / "data" / "pages-review")
