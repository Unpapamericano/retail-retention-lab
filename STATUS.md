# Execution log

1. Created a new, empty `retail-retention-lab` under the resolved Windows home. Verified PowerShell 5.1 and uv 0.13.12. Scope: local 90-day repeat purchase study only.
2. Local uv sync succeeded with CPython 3.12.14, DuckDB 1.5.6 and python-calamine 0.11.0. The first launcher dropped a path separator; reran successfully with `-File setup.ps1`. Lockfile and cache local.
3. First UCI transfer timed out; second transfer via curl.exe succeeded. ZIP validation passed. Recorded ZIP and XLSX SHA-256 in source.json. UCI page confirmed CC BY 4.0. Workbook dimensions excluding headers: 525,461 and 541,910.
4. Full workbook scan and SQL complete. Confirmed 1,067,371 records. Python cross-check agreed for every cohort. Exported retention.csv, eligible.csv, coverage.csv and profile.json. Primary sample: 2,462 repeaters / 5,249 buyers across 21 complete cohorts.
5. Nine synthetic boundary tests passed, zero failures. Recomputed all three aggregate CSVs after making the projection temporary. Their SHA-256 values matched the first run. SQL and Python counts agreed again.
6. Finished README.md and INFORME.md. Verified 21 rows, 2,462 repeaters and 5,249 eligible customers in the primary CSV via PowerShell. Only the original ZIP and workbook remain in ignored data/. No unresolved blockers. No Git operations or publication.

7. Extended SQL and Python to 30/60/90/180 days. Confirmed the primary 90-day CSV did not change. Verified the decision query: 781 / 2,637 = 29.62%.
8. Added offline HTML, real Edge capture, aggregate export and interval chart. Replaced an ambiguous label selector with a role locator. All 16 selections, download and 375px page-width check passed. Ruff initially traversed third-party cache files; scoped it to project sources.
9. Rebuilt in a new local virtual environment from locked cached wheels, using the original pinned workbook. All CSV and HTML hashes matched, 15 tests passed, Ruff check and formatting passed. Dashboard checks passed again. Power BI measures and the remote Actions workflow remain unverified. This checkpoint preceded publication.

10. Published [the public repository](https://github.com/Unpapamericano/retail-retention-lab) and [aggregate dashboard](https://unpapamericano.github.io/retail-retention-lab/). The [Windows CI run](https://github.com/Unpapamericano/retail-retention-lab/actions/runs/51991271958) and [Pages deployment](https://github.com/Unpapamericano/retail-retention-lab/actions/runs/51991286951) passed. The deployed HTML matched the Git blob. The optional full remote source rebuild was skipped on push.

11. Local extension: added exact-time Kaplan–Meier estimates, the fixed-cohort cross-check, `survival.csv`, methods and an offline Time to repeat view. Reran the pinned workbook twice with identical aggregate and HTML hashes. 21 unit/regression checks passed, Ruff passed, and Edge verified 16 cohort states, six timing states, two CSV downloads and mobile widths. This extension has not been pushed or deployed.

## Review candidate (local, no publication)

1. Baseline: main at df2ccc1 with pre-existing survival work retained. 21 tests, both browser views, both exports and Ruff passed before edits. No AGENTS.md existed. Reviewed the four supplied public references and live Pages URL; site-root robots.txt returned 404. Keep a single offline-first lab with portfolio links, not a second application.

2. Decision: should CRM use first-purchase stock-code breadth to estimate return among day-90 non-repeaters? Predefined one logistic model, historical-rate baseline and Brier score before fitting. Train Jan–Aug 2010 entry cohorts, leave Sep–Nov out for label maturity, evaluate Dec 2010–May 2011. Outcomes are association, not uplift. Added project-local analysis and audit dependencies.

3. Raw Python eligibility reconciliation, entry stock codes, temporary outputs and ten quality checks implemented. Rebuilt 1,067,371 records. No invariant violations; unchanged primary results. Interrupted workbook extraction no longer exposes a partial XLSX.
4. Day-90 experiment: 1,283 train / 419 later test buyers; latest training outcome 2011-02-27 precedes first test decision 2011-03-01. Model Brier 0.188592 vs 0.190851 historical rate. Six-block resampling range crosses zero. No operational targeting recommendation.

5. Power BI: validated 84 month × horizon facts, 1,095 calendar dates and four windows. Added SQL views and four star checks. The fact export and model metrics stayed byte-identical. Power Query and DAX documented, not executed.

6. Built responsive DP navigation, date filtering, empty-state handling, entry-month chart and model review. Preserved both prior views, all original filter checks and downloads. Refreshed screenshots with Edge.
7. Added one H1, canonical, description, social card, accessible source links, skip link and semantic landmarks. Verified the existing canonical URL returns HTTP 200. No change to the live site or domain configuration.
8. Added static business summary, backtest table, methodology, monthly reference, license, author and typed JSON-LD. Static text is gated against the underlying counts. No indexation or ranking guarantees.

9. Mobile Lighthouse closeout (local preview, Lighthouse 12.8.2, Chrome 159, three cold navigations per profile): reuse entry-month labels instead of repeatedly constructing locale date formatters for the chart, controls and table. Mobile performance 91/91/97 → 100/100/100; median total blocking time 380.5 → 72 ms. Median mobile LCP 1.12 s, CLS 0. Desktop performance 100/100/98; accessibility, best practices and SEO 100 in all six runs. Local HTTP preview does not compress text. These are lab results, not production or field measurements. Detailed JSON in ignored `data/audit/`; prior runs in `data/audit/prior/`.

10. Full pinned workbook rebuild: all seven CSVs and three generated JSON files kept their SHA-256 values; the report-only rebuild reproduced the HTML. 22 unit tests, Ruff lint/format, offline filter/export checks, no-JS evidence, canonical/JSON-LD checks, keyboard skip link and both views at six widths passed locally. Axe reported no violations in the four audited states. CI now runs the site checks and offers three-run median Lighthouse budgets on manual dispatch. This candidate has not been pushed or deployed; the updated remote workflow and Power BI Desktop are unverified.

## Engineering mandate (local review only)

P0: captured three pre-change full rebuilds, preserved prior Lighthouse reports in ignored storage, and added machine-readable severity, remediation and affected counts to `quality.json`. The complete source rebuild reconciled against independent Python counts; all seven previous CSVs, model and profile matched the checkpoint hashes. 14 blocking checks passed; the identity coverage warning is intentional. Acquisition hashes, required workbook headers, parsing and row counts remain upstream fail-fast checks.

P1: added `behavior.sql` and `behavior.py` with historical RFM cells, gross-value concentration, inter-order gaps, monthly source indicators and complete-cohort sensitivity comparisons. The first staged run rejected a reserved SQL alias before publishing; corrected and rebuilt. The alternative overlap treatment preserves every original invoice key and event timestamp. Source and primary aggregate hashes remain unchanged. No buyer-level export.

P2: profiled main-thread work and same-window interactions before changing rendering. Kept date labels cached and stopped regenerating SVG/table when reselecting the active day. Added static, accessible segment and sensitivity tables without loading network data. Five cold Lighthouse runs per profile, Edge first-navigation vs reload probes, and three instrumented full rebuilds completed. See `docs/performance.md`. Axe passed with the new content and the new table works without JavaScript.

P3: documented provenance and audience-specific entry points, distribution signals, assumptions, sensitivity denominators and measured costs in `docs/`. Static HTML exposes evidence and download links without scripts; prior canonical, metadata, source citations and portfolio navigation remain intact. No deployment or changes to the external portfolio.

P4 and closeout: added fixed-band holdout calibration with an empty-band boundary test; the frozen model and original backtest remain unchanged. Defer CLV and operational targeting (see model card). 27 tests, independent Decimal behavioral verification, and two byte-identical complete final rebuilds passed. Five simulated review perspectives and release limitations are in `docs/validation.md`. No commit, push or merge.

Release candidate `v0.2.0-rc.1`: verified the pinned rebuild and independent Decimal overlap counterfactual, refreshed recruiter landing content and real browser captures. Locked Python and Node installs, 29 unit/regression tests, offline browser checks, local accessibility checks and five Lighthouse runs per profile passed (mobile performance 99/99/100/98/99; desktop 100 throughout). Source distribution allow-list: `public-files.txt`. Versioned, checksum-verified local packaging and rollback: `docs/release.md`. No remote release or change to the portfolio. Power BI source results verified, Desktop execution outstanding.

## Reproduce from the lab root

```powershell
powershell.exe -NoProfile -File setup.ps1
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe analyze.py
.\.venv\Scripts\python.exe verify_behavior.py
.\.venv\Scripts\python.exe browser_check.py
npm ci --prefix qa --ignore-scripts --no-audit
.\.venv\Scripts\python.exe site_review.py --axe --lighthouse --runs 5 --bundle
Start-Process .\dashboard.html
```
