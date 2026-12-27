# Performance evidence, not production promises

Windows 11 Home, Intel i7-11700F, 16 GiB RAM. CPython 3.12.14, DuckDB 1.5.6 (two threads for rebuild), scikit-learn 1.10.0, Edge 159, Chrome 159, Lighthouse 12.8.2 simulated throttling. Local loopback HTTP, no text compression, serial runs, no remote APIs. Browser caches reset per Lighthouse run. OS disk cache not forcibly cleared: fresh process is not cold storage. Do not compare simulated mobile time with unthrottled desktop wall time.

## Dashboard

Five final repetitions, in order; accessibility, best practices and SEO were 100 on every run. Entries below use ms; score is out of 100.

| Profile | Performance scores | TBT | LCP (rounded) | CLS |
|---|---|---|---|---|
| Mobile | 99, 100, 100, 99, 100 | 101.5, 61.5, 0, 105, 82 | 1127, 1117, 1115, 1126, 1091 | all 0 |
| Desktop | 100, 100, 100, 100, 100 | all 0 | 316, 314, 321, 304, 311 | all 0 |

Earlier mobile median TBT was 380.5 ms before month-label caching, 72 ms at the previous checkpoint and 82 ms now. Compared with the immediately preceding checkpoint, this is **10 ms higher**, not a new load-time win. The project still avoids repeated `Intl.DateTimeFormat` allocation. Before this change mobile run 1 showed three long tasks, ~355 ms of style/layout, 740 DOM elements and ~0.1 s boot-up. Final mobile run 2 shows four long tasks, 364 ms style/layout, 49 ms script evaluation, 59 ms parse/compile, 835 elements, ~0.1 s boot-up. The new accessible tables cost DOM/payload. Do not remove them to improve a score. SVG and cohort cells regenerate on actual filter changes; no per-point geometry reads inside the render loop. The timing view already defers its hidden table. No evidence that a different charting stack is necessary.

`browser_benchmark.py` repeats five independent contexts (same browser process), then one reload per context. 390×844, unthrottled Edge. Re-selecting the active day previously rebuilt the SVG and matrix. Median synchronous click + forced layout was **3.0 → 0.2 ms** first navigation (−2.8 ms, ~93%), **2.8 → 0.1 ms** on reload. This is a microbenchmark, not INP. First navigation load event median 107.2 → 90.2 ms, reload 24.1 → 24.3 ms; high first-load variability precludes attribution. Final HTML transfer 49,998 vs 46,863 bytes (+6.7%); reload revalidated (300 bytes). Final JS heap after the probe: 1.66 MB first / 2.36 MB reload, not total browser RSS. Median, ranges and sample deviations are in [measurement summary](measurements.json).

## Data pipeline

Three serial pre-change fresh launches took 13.23, 13.00, 13.53 s wall-clock. The launcher process was not the actual Python worker: its CPU/RSS readings were discarded. Three final fresh launches (including imports) took 15.56 s median (15.25–16.14 s; sample SD 0.45). Roughly +2.33 s / +18% with **additional** validated analysis; not a same-workload engine comparison. Instrumented in-worker pipeline median 13.38 s, 14.72 CPU-s (~1.10 occupied cores), peak working set 649 MB. Dominant phase: workbook projection 9.75 s (~110k source lines/s). Typed CSV ingestion including cleanup 0.45 s (~2.37M lines/s); creating event tables/views 0.25 s; independent reconciliation 1.33 s; extended buyer analytics 0.75 s. View definitions can defer execution to later phases. No P95 from three/five observations.

`EXPLAIN ANALYZE SELECT sum(repeaters), sum(buyers) FROM read_csv_auto('windows.csv') WHERE days=90` scanned the tiny CSV, filtered to 21 rows, then aggregated to (2462, 5249). One diagnostic run took 0.0159 s; not a steady-state latency guarantee. Workbook decoding, not this query, dominates. Materializing private projections to accelerate repeated runs would create a new retention and cleanup obligation.

## Repeat

After locked setup, run `python pipeline_benchmark.py`, `python browser_benchmark.py` and `python site_review.py --axe --lighthouse --runs 5 --bundle` using the project interpreter; install audit tools via `npm ci --prefix qa --ignore-scripts`. All benchmarks operate locally. The first command performs three complete rebuilds. Keep power settings and foreground load comparable. Preserve previous JSON before rerunning Lighthouse; `data/audit/` is local. These are engineering budgets, not field Core Web Vitals or search-ranking evidence.
