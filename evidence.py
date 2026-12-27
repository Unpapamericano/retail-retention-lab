"""Render evidence as HTML, never dependent on a running server or JavaScript."""

import json
from datetime import date
from html import escape

BASE = "https://unpapamericano.github.io/retail-retention-lab/"
REPO = "https://github.com/Unpapamericano/retail-retention-lab"
PORTFOLIO = "https://unpapamericano.github.io/engineering-portfolio/"
TITLE = "90-day repeat purchase analysis with DuckDB | Doncho Panayotov"
DESCRIPTION = "See why 90 days without a purchase is not proof of churn. Explore SQL cohorts, time to repeat and a model backtest on 1,067,371 UCI Online Retail II lines."


def metadata():
    author = {
        "@type": "Person",
        "name": "Doncho Panayotov",
        "url": PORTFOLIO,
        "sameAs": "https://github.com/Unpapamericano",
    }
    dataset = {
        "@type": "Dataset",
        "name": "Retail Retention Lab: monthly repeat purchase counts",
        "description": "Identified buyers and repeaters per fully observed entry month at 30, 60, 90 and 180 days.",
        "creator": author,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "isBasedOn": "https://doi.org/10.24432/C5CG6D",
        "url": BASE + "#evidence",
        "distribution": {
            "@type": "DataDownload",
            "contentUrl": BASE + "windows.csv",
            "encodingFormat": "text/csv",
        },
    }
    graph = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": TITLE,
        "url": BASE,
        "description": DESCRIPTION,
        "author": author,
        "mainEntity": dataset,
        "about": {
            "@type": "SoftwareSourceCode",
            "name": "Retail Retention Lab",
            "codeRepository": REPO,
            "programmingLanguage": ["Python", "SQL"],
            "author": author,
        },
    }
    tags = {
        "og:type": "website",
        "og:title": TITLE,
        "og:description": DESCRIPTION,
        "og:url": BASE,
        "og:image": BASE + "preview.png",
        "og:image:alt": "Repeat purchase dashboard with UCI cohort rates and 95% Wilson intervals",
        "twitter:card": "summary_large_image",
        "twitter:title": TITLE,
        "twitter:description": DESCRIPTION,
        "twitter:image": BASE + "preview.png",
        "twitter:image:alt": "Retail retention cohort comparison",
    }
    parts = [
        f'<link rel="canonical" href="{BASE}">',
        f'<meta name="description" content="{DESCRIPTION}">',
        '<meta name="author" content="Doncho Panayotov">',
        '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 32 32%22%3E%3Crect width=%2232%22 height=%2232%22 rx=%225%22 fill=%22%2310233f%22/%3E%3Ctext x=%223%22 y=%2222%22 font-size=%2218%22 fill=%22white%22%3EDP%3C/text%3E%3C/svg%3E">',
    ]
    for key, value in tags.items():
        attr = "property" if key.startswith("og:") else "name"
        parts.append(f'<meta {attr}="{key}" content="{escape(value)}">')
    parts.append(f'<script type="application/ld+json">{json.dumps(graph)}</script>')
    return "\n".join(parts)


def table(caption, headers, rows):
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
    cells = "".join(
        '<tr><th scope="row">'
        + escape(str(first))
        + "</th>"
        + "".join(f"<td>{escape(str(v))}</td>" for v in rest)
        + "</tr>"
        for first, *rest in rows
    )
    return f'<div class="scroll" tabindex="0" role="region" aria-label="{caption}"><table><caption>{caption}</caption><thead><tr>{head}</tr></thead><tbody>{cells}</tbody></table></div>'


def evidence(out, rows):
    report = json.loads((out / "backtest.json").read_text())
    quality = json.loads((out / "quality.json").read_text())
    fixed = [r for r in rows if 180 in r]
    n = sum(r["buyers"] - r[90] for r in fixed)
    later = sum(r[180] - r[90] for r in fixed)
    main = [r for r in rows if 90 in r]
    if (n, later, len(fixed), sum(r["buyers"] for r in main), sum(r[90] for r in main)) != (
        2637,
        781,
        18,
        5249,
        2462,
    ):
        raise ValueError("Editorial claims require review: cohort population changed")
    if any(quality["violations"].values()) or sum(quality["line_disposition"].values()) != 1067371:
        raise ValueError("Unvalidated data quality summary")
    months = report["months"]
    if (sum(r["buyers"] for r in months), sum(r["returns"] for r in months)) != (
        report["test_buyers"],
        report["test_returns"],
    ):
        raise ValueError("Test aggregates do not balance")
    if report["last_train_label"] >= report["first_test_decision"]:
        raise ValueError("Unsafe time split")
    actual = report["test_returns"] / report["test_buyers"]
    baseline, model = report["baseline"], report["logistic"]
    lo, hi = report["block_range"]
    if not (lo < 0 < hi and model["mean_prediction"] > actual):
        raise ValueError("Review the model recommendation before publishing")
    comparison = table(
        "Later entry cohorts · December 2010 – May 2011",
        ["Method", "Mean forecast", "Brier ↓", "ROC AUC ↑", "Avg. precision ↑"],
        [
            (
                label,
                f"{m['mean_prediction']:.2%}",
                f"{m['brier']:.4f}",
                f"{m['roc_auc']:.3f}",
                f"{m['average_precision']:.3f}",
            )
            for label, m in [("Historical rate", baseline), ("Logistic regression", model)]
        ],
    )
    month_table = table(
        "Day-90 forecast audit",
        ["Entry month", "Buyers", "Returned", "Observed", "Forecast", "Brier Δ"],
        [
            (
                date.fromisoformat(r["cohort"]).strftime("%Y-%m"),
                r["buyers"],
                r["returns"],
                f"{r['returns'] / r['buyers']:.2%}",
                f"{r['forecast']:.2%}",
                f"{r['brier_delta']:+.4f}",
            )
            for r in months
        ],
    )
    behavior = json.loads((out / "behavior.json").read_text())
    metrics = behavior["totals"]
    reference_check = next(s for s in behavior["sensitivity"] if s["label"] == "Reference")
    if (reference_check["buyers"], reference_check["repeaters"]) != (
        sum(r["buyers"] for r in main),
        sum(r[90] for r in main),
    ):
        raise ValueError("Sensitivity reference does not match cohort counts")
    segments = table(
        "Historical buyer segments at the last observation",
        ["Last invoice", "Frequency", "Gross spend", "Buyers", "Gross GBP"],
        [
            (s["r"], s["f"], s["m"], f"{s['buyers']:,}", f"{s['gross_gbp']:,.2f}")
            for s in behavior["segments"]
        ],
    )
    scenarios = table(
        "Observed 90-day sensitivity, complete entry months only",
        ["Population", "Buyers", "Repeaters", "Repeat rate"],
        [
            (s["label"], s["buyers"], s["repeaters"], f"{s['repeaters'] / s['buyers']:.2%}")
            for s in behavior["sensitivity"]
        ],
    )
    reference = table(
        "Complete 90-day cohorts",
        ["Entry month", "Buyers", "Returned", "Repeat rate"],
        [(r["month"][:7], r["buyers"], r[90], f"{r[90] / r['buyers']:.2%}") for r in main],
    )
    return f'''<section class="brief" id="decision">
    <div class="tag">Decision memo · Customer relationship management</div>
    <h2>Should a reminder campaign use the first basket to pick customers?</h2>
    <p><strong>Not on this evidence.</strong> The model expected {model["mean_prediction"]:.2%} of buyers to come back. Only {report["test_returns"]} of {report["test_buyers"]} ({actual:.2%}) did. Predicting a return is also different from predicting whether a reminder would change it.</p>
    <div class="panels"><article><h3>Can the model beat a simple rate?</h3>
    <p>For buyers still waiting on day 90, predict a second purchase by day 180. Compare the training return rate with a logistic regression using only the number of distinct stock codes at the first purchase timestamp, transformed with log(1 + count).</p>
    {comparison}
    <p>Lower Brier means smaller squared probability errors. The model minus baseline difference was {report["brier_delta"]:+.5f}. The middle 95% of 10,000 resamples of six test months ranged from {lo:+.5f} to {hi:+.5f}. With so few months the result is fragile.</p>
    </article><article><h3>What to do instead</h3>
    <p>Refresh the baseline on recent orders. Randomize eligible, consenting buyers at day 90 to a reminder or business as usual. Compare the share buying by day 180 across assigned groups.</p>
    <p>Track complaints, unsubscribes and returns alongside repeat orders. This historical file contains neither consent nor treatment assignments.</p>
    <a href="{REPO}/blob/main/DECISION.md">Read the experiment design</a></article></div>
    <details><summary>Inspect all six test months and the time split</summary>
    <p>Fit once on {report["train_buyers"]:,} January–August 2010 entrants. Exclude the opening month and leave a three-month entry gap. All training outcomes were available before the earliest test decision. A negative Brier difference favors the model. ROC AUC assesses ranking; average precision summarizes precision over recall increments.</p>
    {month_table}<a href="backtest.json" download>Download the model evaluation (JSON)</a></details></section>
    <section class="brief" id="evidence"><div class="tag">Reproducible customer analytics</div>
    <h2>What counts as a repeat purchase?</h2>
    <p>At a UK online retailer, 2,462 of 5,249 identified buyers (46.90%) placed a distinct qualifying invoice within 90 days of their first recorded purchase. Removing the opening month lowers the figure to 43.69%. The first recorded order is not necessarily the first ever.</p>
    <div class="panels"><article><h3>From transaction lines to buyers</h3>
    <p>Python checks the UCI workbook and DuckDB groups positive-price, positive-quantity purchases by buyer and invoice across the overlapping sheets. Exclude cancellations and anonymous lines. A new invoice must occur strictly later, no more than 90 days after entry.</p>
    <p>The historical file covers December 2009 to December 2011. The main rate uses 21 complete entry months. For a fair 180-day comparison, the same 18 months are used at every horizon. Time to repeat uses Kaplan–Meier to account for observation ending before a repeat. Seasonal changes may bias that estimate.</p>
    <a href="{PORTFOLIO}retail/">Explore the original 90-day case study</a></article>
    <article><h3>Source checks</h3><dl><dt>1,067,371</dt><dd>Original UCI lines</dd><dt>{quality["line_disposition"]["missing_customer"]:,}</dt><dd>Missing a customer ID</dd><dt>{quality["line_disposition"]["eligible"]:,}</dt><dd>Eligible lines</dd><dt>{len(quality["violations"])}</dt><dd>Data integrity checks passed</dd></dl>
    <a download href="quality.json">Download quality checks (JSON)</a></article></div>
    <details id="customer-mix"><summary>Buyer segments, order value and sensitivity</summary>
    <p>Across {metrics["buyers"]:,} identified buyers, gross positive invoice value averaged £{metrics["aov_gbp"]:,.2f} per invoice. The highest-spending 1% (rounded up) contributed {metrics["top_one_pct_share"]:.2f}% of gross value. Investigate concentration before using averages to set a campaign budget. Gross is neither net sales nor predicted lifetime value.</p>
    {segments}<p>Recency is days since last purchase at the file watermark. Spend is relative to the median identified buyer. These historical labels are not predictions.</p>
    {scenarios}<p>Entry bulk means at least 100 units on one first-timestamp line, not a confirmed wholesaler. The credit scenario excludes buyers with any C-prefixed invoice over the whole file: a retrospective mix comparison, not a prospective rule or a refund adjustment.</p>
    <a download href="behavior.json">Download segments, sensitivity and monthly quality indicators (JSON)</a></details>
    <details id="reference"><summary>Reference table · 21 monthly cohorts</summary>{reference}</details>
    <p><a download href="windows.csv">Monthly repeat counts (CSV)</a> · <a download href="survival.csv">Time to repeat (CSV)</a> · <a download href="source.json">Source hashes (JSON)</a></p>
    <p>To reproduce, clone the <a href="{REPO}">Python and SQL project</a>, run <code>setup.ps1</code> with uv and Python 3.12.14, then <code>analyze.py</code> in the project environment. Read the <a href="{REPO}/blob/main/retention.sql">cohort query</a> or see <a href="{PORTFOLIO}global-explorer.html">Doncho’s economic data explorer</a>.</p>
    </section>'''
