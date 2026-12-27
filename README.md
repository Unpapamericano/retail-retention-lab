# Customer Retention Intelligence | Cohort analysis with Python and DuckDB

**Business decision:** use 90 days of inactivity as a review point, not a churn label. This reproducible analytics project follows **1,067,371 original transaction lines** from UCI Online Retail II through invoice reconciliation, complete observation windows and an offline decision dashboard.

| Question | Verified result | Interpretation |
|---|---|---|
| How many buyers repeat within 90 days? | **2,462 / 5,249 (46.90%)** in 21 complete entry cohorts | First *observed* order is not necessarily acquisition. Excluding the opening month gives 43.69%. |
| How many return later? | **781 / 2,637 (29.62%)** of day-90 non-repeaters in 18 cohorts observed through day 180 | A reminder cannot take credit for all subsequent orders. |
| How concentrated is historical spending? | **59 of 5,878 buyers contributed 31.89%** of overlap-adjusted gross order value | Eight RFM segments separate recency, invoice frequency and historical spend. Neither gross value nor past spend is profit or predicted CLV. |
| Should CRM target by first-basket breadth? | **No operational rollout.** On 419 later buyers the model forecast 34.29% returns; 22.91% returned | The small Brier improvement is not robust across six holdout months and does not establish uplift. |

**Start here:** open `dashboard.html` locally for the release candidate. Explore the cohort matrix and time-to-repeat view, then inspect [source quality](quality.json), [RFM aggregates](behavior.json), [overlap sensitivity](overlap.json) and the [model card](docs/methodology.md). No account, server or raw customer records are required.

**[Open the interactive dashboard →](https://unpapamericano.github.io/retail-retention-lab/)** · [Inspect the SQL](retention.sql) · [Check the automated tests](https://github.com/Unpapamericano/retail-retention-lab/actions/workflows/checks.yml)

**29.62% of buyers who had not reordered by day 90 returned by day 180.** That is 781 of 2,637 buyers without an early repeat, in 18 cohorts observed for the full six-month window. A day-90 reminder deserves a controlled test, not automatic credit for later sales.

[Doncho Panayotov](https://github.com/Unpapamericano) · Python · DuckDB SQL · 1,067,371 UCI transaction lines · [Decision memo & experiment](DECISION.md) · [Power BI handoff](POWER_BI.md)

[![Real dashboard capture showing the 90-day rate and the same-sample comparison](preview.png)](https://unpapamericano.github.io/retail-retention-lab/)

**Explore without installing anything:** download [dashboard.html](dashboard.html) using GitHub's Download raw file button, then open it locally. It works offline. Select **Same cohorts through 180 days** to hold the population constant. Exclude the opening month to see the effect of incomplete purchase history.

**Local review candidate (not yet deployed):** the [day-90 backtest](backtest.json) compares a first-basket model with the historical return rate. Its Brier score was 0.188592 versus 0.190851 on 419 later buyers; the six-month resampling interval for the difference includes zero. This does not justify choosing campaign recipients by score. See [verification results and reproduction commands](STATUS.md#reproduce-from-the-lab-root). The published dashboard may differ from the local HTML.

**Engineering review:** [Business decision](docs/business-case.md) · [Architecture & provenance](docs/architecture.md) · [Data quality](docs/data-quality.md) · [KPI contracts](docs/data-dictionary.md) · [Sensitivity & model card](docs/methodology.md) · [Performance measurements](docs/performance.md) · [Limitations](docs/limitations.md) · [Validation and review](docs/validation.md). Open **Buyer segments, order value and sensitivity** in the standalone HTML for verified historical results, or download [the aggregate JSON](behavior.json). To use adjacent evidence downloads offline, keep the aggregate files next to the HTML; the interactive dashboard itself remains self-contained.

## Two questions, two denominators

| Window | Same 4,933 buyers | Cumulative repeat rate |
|---|---:|---:|
| 30 days | 1,121 | 22.72% |
| 60 days | 1,856 | 37.62% |
| 90 days | 2,296 | 46.54% |
| 180 days | 3,077 | 62.38% |

The matched sample answers **when** customers return. For the broadest fully observed **90-day** estimate, three more months are available:

**2,462 of 5,249 identified buyers (46.90%)** placed another qualifying invoice within 90 days of their first observed purchase, across 21 monthly cohorts with complete follow-up (December 2009–August 2011). This pooled rate weights customers equally, not months. It describes historical purchasing, not causal impact, lifetime retention or confirmed customer acquisition.

[Monthly results](retention.csv) · [Coverage audit](coverage.csv) · [SQL](retention.sql) · [Source manifest](source.json) · [Spanish brief](INFORME.md)

## Time to repeat | what happens after day 90?

Open **Time to repeat** in the standalone dashboard. Choose any 30-day starting point from day 0 to day 150. The new view estimates the chance of a *first* repeat in the following 30 days among buyers who have not yet returned. The original filters apply only to **Cohort rates**.

![Time to repeat with day 90 selected](timing.png)

At day 90, 2,797 buyers were still under observation without a repeat. There were 361 first repeats and 40 observation cutoffs in the next 30 days. The Kaplan–Meier conditional estimate is **12.98%**. In the 18 fully followed cohorts, the observed fraction is 336 / 2,637 = **12.74%**. Neither figure measures the effect of sending a reminder.

[Risk table](survival.csv) · [Event-time SQL](survival.sql) · [Estimator](survival.py) · [Methods and limitations](SURVIVAL.md)

## Reproduce locally

Windows PowerShell 5.1, uv, CPython 3.12.14 x64 and Windows curl.exe. Run from the project directory. The setup command uses a child process to keep environment changes local. No virtual environment activation is needed.

```powershell
powershell.exe -NoProfile -File setup.ps1
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe analyze.py
Start-Process .\dashboard.html
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe browser_check.py
```

`uv.lock` pins DuckDB 1.5.6 and python-calamine 0.11.0. Tests use synthetic boundaries and public aggregate regression snapshots; no workbook is needed for them. `browser_check.py` uses Playwright with installed Edge in a fresh offline browser context (`--capture` refreshes the screenshot). Run `python report.py` with the project interpreter to regenerate the HTML from the aggregate CSV/JSON files and templates. `analyze.py` calls `acquire.py`, downloads the UCI ZIP when absent, checks local SHA-256 pins, reads the workbook, validates the schema and counts, and runs `retention.sql` in memory. The first download needs internet. A changed archive fails closed; do not silently replace the manifest. Raw files stay in ignored `data/`; share only the aggregate outputs. The transient projection is removed after import.

```mermaid
flowchart LR
  UCI[UCI XLSX] --> A[Verify hashes and schema]
  A --> B[DuckDB invoice events]
  B --> C[First and next observed purchase]
  C --> D[Complete cohort windows]
  D --> E[Python reconciliation]
  E --> F[Aggregate CSVs]
  F --> G[Offline dashboard]
  F --> H[Power BI input]
```

[windows.csv](windows.csv) contains one row per fully followed month and horizon; missing cells are not zero. Dashboard intervals use the Wilson score method (95%, independent Bernoulli model). These are descriptive model-based intervals, not a measure of dataset completeness or evidence of causal differences. Do not compare overlapping windows as independent groups.

## Definition and measurement decisions

1. A purchase requires an identified customer, a nonblank invoice not starting with C (trimmed, case-insensitive), a timestamp, positive quantity and positive price. An invoice qualifies if at least one line qualifies. Cancellation lines do not undo a previous order; this is not net sales. No imputation or shared anonymous buyer.
2. Group by **customer ID and invoice** across the two sheets; use the earliest qualifying timestamp. This removes line multiplicity from the purchasing event, not from the source. The sheets overlap on December 1–9, 2010. Of 36,969 qualifying customer-invoice pairs, 776 occur on both sheets and 64 have more than one timestamp. Reuse of an invoice number for the same buyer would be collapsed.
3. For each customer, let `t0` be their earliest qualifying invoice time. The cohort is the calendar month of `t0`. Count the customer once if a distinct invoice falls in **(t0, t0 + 90 days]**. Simultaneous invoices do not establish sequence. Times are workbook wall-clock values; no timezone conversion or rounding to dates.
4. Observation ends at the latest timestamp on **any** raw line, 2011-12-09 12:50. Require `t0 + 90 days <= end` even if an earlier repeat is already visible. September 10 at 12:50 is the last eligible start. This assumes uninterrupted coverage between observed endpoints, not independently guaranteed by UCI.
5. `retention.csv` includes only months where the next month start plus 90 days is at or before the watermark. For each cohort, `repeat_pct = 100 × repeat_customers / eligible_customers`, rounded to two decimals. `eligible.csv` also includes fully followed buyers from partial months, flagged `full_month=False`. `coverage.csv` includes every cohort; zero eligible buyers means **no estimable rate**, not zero retention. No ID is present in any output CSV.

## Evidence and sensitivity

| Workbook sheet | Data rows | Missing customer ID |
|---|---:|---:|
| Year 2009-2010 | 525,461 | 107,927 |
| Year 2010-2011 | 541,910 | 135,080 |
| Total before invoice grouping | 1,067,371 | 243,007 |

See [profile.json](profile.json) for the eight source headers, timestamps and counts. The 805,549 qualifying lines represent 5,878 identified buyers. Missing IDs affect 22.77% of raw lines, not necessarily that percentage of customers. Identified buyers may behave differently.

- Including the 32 mature September 2011 starters gives 2,484 / 5,281 = **47.04%**. The other 597 buyers lack full individual follow-up. September's 22 / 32 is not an estimate for all 189 September starters.
- History starts on 2009-12-01 at 07:45. Earlier purchases are invisible. The first cohort may include established buyers; excluding December 2009 gives 1,876 / 4,294 = **43.69%**. This sensitivity check does not eliminate left truncation.
- Local verification includes synthetic boundary tests, aggregate regression tests, 16 dashboard filter combinations, six time landmarks, both CSV exports and mobile width checks. [Windows CI configuration](.github/workflows/checks.yml) includes optional full replication on manual dispatch. Python independently filters the shared projection and checks every cohort denominator and numerator; it cannot verify completeness of UCI's underlying records. Two full executions produced identical aggregate CSV hashes. See the [release checklist](docs/release.md).

## Attribution

Daqing Chen, [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), UCI Machine Learning Repository, [DOI 10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: selected fields, excluded ineligible lines, consolidated invoice events, calculated monthly aggregates. Hashes in `source.json` were computed locally, not supplied by UCI.
