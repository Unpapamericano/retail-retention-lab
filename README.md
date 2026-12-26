# Retail Retention Lab | Is 90 days too early to call churn?

**[Open the interactive dashboard →](https://unpapamericano.github.io/retail-retention-lab/)** · [Inspect the SQL](retention.sql) · [Check the automated tests](https://github.com/Unpapamericano/retail-retention-lab/actions/workflows/checks.yml)

**29.62% of buyers who had not reordered by day 90 returned by day 180.** That is 781 of 2,637 buyers without an early repeat, in 18 cohorts observed for the full six-month window. A day-90 reminder deserves a controlled test, not automatic credit for later sales.

[Doncho Panayotov](https://github.com/Unpapamericano) · Python · DuckDB SQL · 1,067,371 UCI transaction lines · [Decision memo & experiment](DECISION.md) · [Power BI handoff](POWER_BI.md)

[![Real dashboard capture showing the 90-day rate and the same-sample comparison](preview.png)](https://unpapamericano.github.io/retail-retention-lab/)

**Explore without installing anything:** download [dashboard.html](dashboard.html) using GitHub's Download raw file button, then open it locally. It works offline. Select **Same cohorts through 180 days** to hold the population constant. Exclude the opening month to see the effect of incomplete purchase history.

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

`uv.lock` pins DuckDB 1.5.6 and python-calamine 0.11.0. Tests use synthetic boundaries and public aggregate regression snapshots; no workbook is needed for them. `browser_check.py` uses Playwright with installed Edge in a fresh offline browser context (`--capture` refreshes the screenshot). Run `python report.py` with the project interpreter to regenerate the HTML from the CSVs alone. `analyze.py` calls `acquire.py`, downloads the UCI ZIP when absent, checks local SHA-256 pins, reads the workbook, validates the schema and counts, and runs `retention.sql` in memory. The first download needs internet. A changed archive fails closed; do not silently replace the manifest. Raw files stay in ignored `data/`; share only the aggregate outputs. The transient projection is removed after import.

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
- Local verification: 15 automated tests across `test_retention.py` and `test_report.py`, plus 16 dashboard filter combinations, CSV export and a mobile width check. [CI](.github/workflows/checks.yml) runs the offline checks on Windows. The full UCI download and rebuild are optional on manual dispatch. The real run independently groups the SQL-filtered lines in Python and checks every monthly denominator and numerator. This cross-check shares the line filter; it is not independent validation of source completeness. Two full executions produced identical aggregate CSV hashes.

## Attribution

Daqing Chen, [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), UCI Machine Learning Repository, [DOI 10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: selected fields, excluded ineligible lines, consolidated invoice events, calculated monthly aggregates. Hashes in `source.json` were computed locally, not supplied by UCI.
