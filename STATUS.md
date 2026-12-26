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

## Reproduce from the lab root

```powershell
powershell.exe -NoProfile -File setup.ps1
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe analyze.py
.\.venv\Scripts\python.exe browser_check.py
Start-Process .\dashboard.html
```
