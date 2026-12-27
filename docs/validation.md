# Validation and simulated review

Local candidate only. No commit, push, merge, model deployment or update to the live portfolio. Follow [STATUS](../STATUS.md#reproduce-from-the-lab-root) for setup and browser checks. Run `python verify_behavior.py` separately against the pinned source. Full source replication and Lighthouse also have a manual Windows CI path; the updated remote job was not run.

**Evidence:** 27 unit/regression tests passed, including repeated within-sheet lines vs cross-sheet overlap, warning/non-blocking disposition, deliberate duplicate outcome with persisted blocker record, equal-time leakage, empty and boundary calibration bins. Two full final rebuilds produced identical CSVs, JSON and HTML; all seven legacy aggregate CSVs plus model/profile retained their baseline hashes. Python reconciled the DuckDB repeat counts at every horizon. A separate Decimal implementation verified value, segment, concentration, interval and sensitivity results. The two implementations share workbook parsing and pinned source, not transformation SQL. This does not independently verify UCI's underlying records.

**Interface:** Edge exercised all 16 cohort states, six timing landmarks, date filters, reset, empty state and two CSV exports offline. On HTTP, both views passed six viewport widths (320–1920 px), no-JS evidence tables, skip navigation and local link checks; axe found no automated violations in four tested view/width combinations. This is not a full screen-reader or accessibility certification. Lighthouse and sample dispersion: [performance evidence](performance.md).

**Release boundary:** `site_review.SITE` enumerates exportable files, not folders. Nested `data/`, raw projections, order/customer keys and row-level model predictions are excluded. Monthly and segment tables publish counts, not customer lists. The Python reference and model use identifiers in memory only beyond the temporary projection. The project is not a secure data warehouse. Re-audit every new field and aggregate grain; do not copy all files to Pages.

## Independent review perspectives (simulated, not endorsements)

| Lens | Evidence and concrete weakness | Proposed next gate |
|---|---|---|
| NVIDIA-style performance | `browser_benchmark.py` isolates a redundant interaction; `docs/performance.md` distinguishes it from load and INP. No cold-storage run, real phone or field trace. | Test a representative physical handset after release approval; record field LCP/INP only with a suitable privacy basis. |
| Alibaba-style data platform | `contracts.py` surfaces identity incompleteness and aborts on invalid grains. `analyze.py` validates before per-file replacement, but interruption during the replacement loop can mix generations. | Publish immutable versioned directories with one manifest switch before scheduling multi-writer builds. |
| TSMC-style process quality | `behavior.json` separates volume, overlaps and credits by month. Only two annual cycles and one partial month limit process-control inference. | Gather comparable exposure and adjudicated incidents across additional releases; establish seasonal limits before paging operators. |
| Swiss risk analytics | `calibration.csv` and `docs/methodology.md` show systematic overprediction and a six-block interval crossing zero. Linked returns and campaign assignment are absent. | Revalidate on recent net-order data; run a consented holdout before using scores to allocate spend. |
| German BI hiring manager | `bi.sql`, `POWER_BI.md` and the independent reference give traceable denominators. Power BI Desktop measures have not been executed. | Validate imported relationships, weighted ratios, slicer totals and blank handling in Desktop; retain an anonymized test record. |

Ready for human review and a local demonstration. Publication, a remote CI run and an operational deployment decision are distinct gates.
