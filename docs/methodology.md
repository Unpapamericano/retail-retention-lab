# Sensitivity, uncertainty and model card

| Horizon | Independently eligible (returners / buyers) | Same 18 cohorts (returners / 4,933 buyers) |
|---|---:|---:|
| 30 days | 1,304 / 5,659 · 23.04% | 1,121 · 22.72% |
| 60 days | 2,069 / 5,438 · 38.05% | 1,856 · 37.62% |
| 90 days | 2,462 / 5,249 · 46.90% | 2,296 · 46.54% |
| 180 days | 3,077 / 4,933 · 62.38% | 3,077 · 62.38% |

Opening-month exclusion gives 1,876/4,294 (43.69%). Excluding buyers with a first-timestamp line of ≥100 units gives 2,233/4,810 (46.42%); this is a bulk proxy, not a verified wholesale label. Removing buyers with *any* recorded credit gives 924/2,867 (32.23%). The last comparison changes the population using future history and selects against buyers with more chances for a credit. It is not a corrected retention rate. Missing IDs cannot be assigned a plausible repeat count without linkage assumptions. Compare the monthly coverage data instead of treating unidentified lines as new customers.

For gross value only, group equal projected tuples (customer, invoice, timestamp, stock, quantity, decimal price) per sheet and keep the maximum sheet multiplicity. This preserves repeated items within a sheet. Adjusted gross is £17,431,551.18 versus £17,743,429.18 without overlap adjustment; the difference is £311,878. Invoice counts/times agree exactly with the primary purchase model. A matching line need not be a proven duplicate. Refunds, tax, shipping and cost allocation are not reconciled; do not report profit or recognized revenue.

Wilson 95% limits for the broad 90-day rate are 45.56%–48.26% under an independent Bernoulli interpretation. The extract counts themselves are exact; a binomial interval does not cover identification, seasonality or selection bias. See [survival assumptions](../SURVIVAL.md) for conditional vs cumulative estimates.

## Model card: day-90 basket breadth, research only

**Question:** among buyers still waiting at day 90, does log(1 + distinct first-timestamp stock codes) improve the probability forecast of a repeat by day 180? Single scikit-learn logistic regression; fixed historical training rate is the comparator. Training Jan–Aug 2010 (447 returns / 1,283), three-month entry gap, temporal holdout Dec 2010–May 2011 (96/419). Buyers occur once. No test tuning, future orders or future refunds as inputs. Last training label precedes first test scoring date. Opening month omitted.

| Test metric | Training rate | Logistic |
|---|---:|---:|
| Brier (lower better) | 0.190851 | 0.188592 |
| ROC AUC | 0.5000 | 0.5651 |
| Average precision (not trapezoidal PR area) | 0.2291 | 0.2714 |
| Mean predicted probability | 34.84% | 34.29% |

Observed 22.91%. The paired Brier difference is −0.002259; resampling six entire entry months 10,000 times (seed 42) gives a central 95% range [−0.007284, +0.001438]. Not a robust population confidence interval: too few blocks, unknown temporal dependence. Monthly forecasts/observed counts in `backtest.json` reveal calibration drift. The [fixed-band calibration table](../calibration.csv) preserves empty bands as unavailable. In the largest band [0.3, 0.4), the mean forecast was 34.96% versus 56/240 (23.33%) observed. The highest band contains only three buyers; do not infer a reliable upper-tail rate. No cost ratio, campaign capacity or consent data justifies a precision/recall/F1 threshold or a lift-based targeting cutoff. Do not select a tree, boosting model or threshold on this holdout. Keep the simple baseline for comparison; neither model estimates intervention response.
