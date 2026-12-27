# Public contracts and assumptions register

Grains and quantities below are the interpretation contract. A blank window is insufficient follow-up, not a measured zero. Source wall-clock timestamps have no inferred timezone.

| Decision / artifact | Numerator or statistic | Denominator, eligibility and window | Principal bias / limit |
|---|---|---|---|
| Compare repeat horizons (`windows.csv`) | Unique buyers with a strictly later eligible invoice within 30/60/90/180 elapsed days inclusive | Buyers entering each complete monthly cohort; pool counts, not percentages. Fixed comparison requires 180-day maturity at all horizons. | First observed is not first ever. Anonymous and nonpositive lines excluded. |
| Review late returns | Buyers first returning on days (90,180] | Buyers still waiting after 90 days in 18 complete 180-day cohorts | Not incremental marketing effects. |
| Assess time to repeat (`survival.csv`) | Product-limit survival, conditional return = 1 − S(end)/S(start) | All identified buyers still awaiting a second purchase, censored at watermark; six 30-day intervals | Assumes non-informative censoring. See SURVIVAL.md for ties and fixed-cohort validation. |
| Size historical segments (`behavior.json`) | Buyer count and sum of adjusted positive invoice value per recency × frequency × monetary cell | All 5,878 identified buyers at watermark, calendar days since last purchase ≤90 vs >90; one vs multiple invoices; below vs at/above sample median spend | Snapshot exposure varies; no acquisition or churn labels. |
| Compare order value and frequency | Gross adjusted GBP / invoice count; invoice count / buyer count | All positive eligible purchases over file; no returns netted | High spenders and unlinked credits distort economic interpretation. |
| Measure concentration | Gross adjusted spend of top ceil(1% × buyers) by historical spend | Total identified gross adjusted spend; deterministic ID tie-break internal only | Descriptive contribution, neither margin nor CLV. |
| Describe purchase gaps | Median elapsed days between adjacent distinct purchase timestamps per buyer | Observed adjacent pairs only, no censored final gap | Repeaters and frequent buyers overrepresented. |
| Monitor capture | Missing identity lines or other specified indicators | All source lines in month; counts can overlap outside disposition report | Not customer-level missingness. |
| Compare forecasts (`backtest.json`) | Mean squared probability error (Brier); ranking metrics, mean forecast vs observed rate | One row per eligible day-90 buyer on later time holdout; outcome by day 180 | Changing baseline, few temporal blocks; no treatment assignment. |

`calendar.csv` has one row per date, `horizons.csv` one per horizon, `windows.csv` one per (cohort, days), integer counts with 0 ≤ repeaters ≤ buyers. `coverage.csv` retains incomplete months; `eligible.csv` includes individually mature buyers; `retention.csv` restricts the 90-day estimate to complete entry months. `source.json` records identity/license; `profile.json` raw coverage; `quality.json` dispositions and checks. `behavior.json` contains no individual scores, account identifiers or transaction samples.
