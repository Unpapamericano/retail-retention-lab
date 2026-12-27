# Independent release reconciliation

Read `windows.csv` by horizon, not as additive customer counts across rows. The broad 90-day denominator is 5,249; the delayed-return denominator is the 4,933 fixed-cohort buyers minus 2,296 early repeaters. Its numerator is 3,077 minus 2,296. See `test_release.py`, the eight sensitivity results in `docs/methodology.md`, and the separately implemented source cross-checks in `analyze.py` and `verify_behavior.py`. The risk table uses right censoring rather than full-month eligibility. Selection bias, missing history and unknown treatment exposure remain. The observed mean return is 96/419 in the model holdout, not 96/5,249. Do not mix this with naturally delayed returns in 18 cohorts.

## Overlap: what changes and what does not

`verify_behavior.py` independently groups projected tuples by customer, invoice, timestamp, stock, quantity and Decimal price, then compares total sheet multiplicity with the maximum single-sheet multiplicity. Distinct tuples and within-sheet multiplicity survive. It checks [overlap.json](../overlap.json), which publishes aggregate before/after values only. To change the reference intentionally, run `python verify_behavior.py --write-overlap` and review the diff before release.

| KPI | All copies → overlapping copies adjusted |
|---|---|
| Eligible source rows | 805,549 recorded; 14,504 excess projected copies across 776 invoices and 573 buyers. Source/disposition counts remain raw. This is not a finding of 14,504 erroneous purchases. |
| Gross positive value | £17,743,429.18 → £17,431,551.18 (−£311,878.00), before refunds; not recognized revenue. |
| Average gross invoice | £479.95 → £471.52 across the same 36,969 invoices. |
| Top 1% spend contribution | 31.94% → 31.89% of the respective gross totals; the top group is re-ranked in each scenario. |
| Median buyer spend / RFM | £898.915 → £869.80. Recency and frequency do not change; 68 buyers change monetary band. `overlap.json:segments` supplies numerator, count and gross for each of the eight cells in both scenarios. |
| Monthly extremes | December 2010 maximum gross invoice £31,770.98 → £15,885.49. No other monthly maximum changes. Raw volume, missing IDs, cancellations and quantity diagnostics are unchanged by design. |
| Behavior and prediction | No event or earliest timestamp removed. The 5,878 buyers, all invoice frequencies, purchase intervals, inactivity durations, cohort numerators/denominators, survival risk sets and conditional rates are unchanged. Number of distinct entry stock codes is unchanged; model feature, label, time split and backtest therefore do not depend on copy weighting. The entry bulk proxy tests line quantity, not sum of copies. |

**Disclosure boundary:** public aggregate fields and source provenance, not customers or invoice samples. Intentional public author and dataset-creator attribution remains. Source code mentions field names, not real buyer values. Release verification checks an explicit file inventory and rejects common credential and user-path patterns; it is not a universal proof that arbitrary text contains no secret. Raw workbook, archive, environment, profiles, detailed audit logs, `.git` and local release store are outside that inventory.

**Evidence scope:** tests, local source rebuilds and browser audits can be reproduced locally. Prior benchmark measurements are historical laboratory observations, not promises about this build. Remote CI, the release URL and the Desktop BI runtime are not verified for this candidate.
