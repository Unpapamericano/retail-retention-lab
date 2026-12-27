"""Five independent browser contexts; compare first navigation and same-context reload."""

import json
from statistics import median, stdev

from playwright.sync_api import sync_playwright

from site_review import preview


def measure() -> dict:
    runs = {"first": [], "reload": []}
    with preview() as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge")
        for _ in range(5):
            page = browser.new_page(viewport={"width": 390, "height": 844})
            cdp = page.context.new_cdp_session(page)
            cdp.send("Performance.enable")
            for label in runs:
                if label == "first":
                    page.goto(url)
                else:
                    page.reload()
                values = page.evaluate("""() => {const nav=performance.getEntriesByType('navigation')[0];
                    const button=document.querySelector('#days button[aria-pressed="true"]');
                    const t=performance.now();button.click(); void document.querySelector('#grid').offsetHeight;
                    return {loaded_ms:nav.loadEventEnd, same_window_render_ms:performance.now()-t,
                    transferred_bytes:nav.transferSize};}""")
                values["js_heap_bytes"] = cdp.send("Runtime.getHeapUsage")["usedSize"]
                runs[label].append(values)
            page.context.close()
        browser.close()
    summary = {
        label: {
            key: {
                "median": median(v[key] for v in rows),
                "min": min(v[key] for v in rows),
                "max": max(v[key] for v in rows),
                "sd": stdev(v[key] for v in rows),
            }
            for key in rows[0]
        }
        for label, rows in runs.items()
    }
    return dict(raw=runs, summary=summary)


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
