# Source quality and process review

`quality.json` has rule IDs, observed and expected values, affected counts, severity, status and remediation. A failed BLOCKER aborts staged generation; a failure inside the SQL quality gate also writes `data/quality-failure.json` locally. Earlier manifest, parsing and schema errors raise exceptions before aggregate reporting. WARNING permits publication with a limitation. INFORMATION records the snapshot size. For count reconciliation, affected is the absolute count discrepancy, not an identified set of bad people.

**Disposition is exhaustive and mutually exclusive**, in order: missing identity (243,007; not linkable), missing invoice (0; cannot establish order grain), cancellation (18,744; credit is not a purchase), missing/nonpositive quantity (0 additional after earlier exclusions), missing/nonpositive price (71; not positive-value purchases), eligible (805,549). Total 1,067,371. Nothing is deleted from the source. Missingness is 22.77% of lines, not 22.77% of buyers. All 14 blocking grain, validity, balance and join rules pass. Four pinned distribution checks pass; the identity warning fails intentionally. Schema names and order, typed numeric/time parsing, sheet counts and checksum gates supplement this report.

**Monthly monitoring.** `behavior.json:monthly` has calendar-month raw line counts, anonymous lines, C-prefix lines, missing/nonpositive quantities, projected overlap copies and maximum gross invoice value. Divide raw counts by that month's lines; unlike disposition, these indicators overlap. Overlap and gross invoices use invoice start month. Duplicate invoice numbers across line items are normal, not defective orders. 776/36,969 buyer-invoice keys span sheets; 64 span timestamps. Neither implies 776 refunds or 64 duplicate purchases.

| Observation | Interpretation and follow-up |
|---|---|
| November 2010 and 2011 had 78,015 and 84,711 lines. December 2011 ends on day 9. | Holiday demand is plausible. Compare like calendar periods, not a partial month against a full November. |
| January 2011 has 13,235 anonymous lines out of 35,147 (37.66%). | Coverage changed; guest checkout or account capture are hypotheses. No identity imputation. |
| May 2010 has 983 C-prefix lines and 1,352 missing/nonpositive quantities in 35,323 lines. | Credits can also have negative quantities. Check return reasons; do not sum overlapping flags. |
| December 2010 carries all 14,504 removed cross-sheet projected copies. | Known source-sheet overlap. Matched fields are not a globally unique source line ID. |
| December 2011 has a gross invoice of £168,469.60. | Confirm against linked credits and account type; a large legitimate order or later reversal is possible. It is not net revenue. |

Only about two annual cycles, an overlap month, a truncated final month and a single pinned file exist. An EWMA, MAD limit or change-point on pooled months would confound seasonality and truncated exposure. Report observed extrema and like-month comparisons; no calibrated control chart or false-alarm rate. Runtime baselines use repeated local executions, not a production SLA. Current blocker failure rate is 0/14 on this extract, not an estimate of long-run process capability. For ongoing monitoring collect multiple releases, exposure days, investigation outcomes and comparable machine timings before defining limits.
