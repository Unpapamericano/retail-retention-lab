# Methods | time to first repeat

**Question:** Among buyers with no second qualifying invoice after `s` elapsed days, what share return by `s + 30`? This is a population estimate, not individual churn prediction. It is not the percentage of all buyers ordering during that month.

## Two designs

1. **Observed comparison:** use the 18 cohorts with complete 180-day coverage. Remove earlier repeaters at each landmark; divide new first repeats by remaining buyers. This is a descriptive benchmark with no censoring adjustment, not an untreated group.
2. **Product-limit estimate:** start with all 5,878 identified buyers. Each time origin is the first observed qualifying invoice. Stop at the next distinct later invoice (event), or at the last timestamp in the dataset if there is no repeat (right censoring). No customer contributes after either exit. Earliest recorded purchase need not mean acquisition.

`survival.sql` groups exact elapsed durations, not rounded days. At each duration `t`, `n(t)` includes everyone still observed just before `t`, including those censored exactly then. With `d(t)` events, multiply survival by `1 − d(t)/n(t)` and then remove events and censors. Censors at time zero are removed before the first interval. Rows after day 180 still contribute to earlier risk sets. Publish only aggregate 30-day intervals `(s, e]`.

- `km_next_30 = 1 − S(e)/S(s)`; conditional on no earlier repeat.
- `km_cumulative = 1 − S(e)`; relative to initial entry.
- `at_risk − events − censored` equals the next row's `at_risk`.
- `matched_events / matched_at_risk` gives the complete-cohort comparison. Never add cumulative rates or sum risk sets across rows.

| Elapsed days | At risk at start | Events | Censored | Conditional estimate | Cumulative estimate |
|---|---:|---:|---:|---:|---:|
| (0, 30] | 5,878 | 1,353 | 130 | 23.21% | 23.21% |
| (30, 60] | 4,395 | 864 | 116 | 19.91% | 38.50% |
| (60, 90] | 3,415 | 497 | 121 | 14.86% | 47.63% |
| (90, 120] | 2,797 | 361 | 40 | 12.98% | 54.43% |
| (120, 150] | 2,396 | 269 | 35 | 11.31% | 59.58% |
| (150, 180] | 2,092 | 189 | 31 | 9.08% | 63.25% |

## Interpretation and checks

The three 90-day numbers answer different questions: 46.90% observed across all 21 complete 90-day cohorts, 46.54% observed across the 18 complete 180-day cohorts, and 47.63% estimated using all available follow-up. Neither selection nor calendar time is randomized. Late entrants have less follow-up and may differ because of seasonality. This can violate the independent-censoring assumption; the adjustment is not necessarily more accurate. Wilson intervals in the cohort view do **not** apply to these estimates.

The build checks risk counts against direct SQL landmark queries and matched counts against the cohort exports. Tests cover tied events and censoring, event boundaries, zero follow-up, invalid risk sets and a real-data regression. Aggregate intervals alone cannot reproduce exact event-time weights; rerun `analyze.py` to reconstruct the source risk sets. See [the decision memo](DECISION.md) for a proposed randomized test rather than a causal interpretation of this curve.
