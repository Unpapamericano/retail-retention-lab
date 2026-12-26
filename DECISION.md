# Decision memo | Should we treat day 90 as churn?

**Recommendation: keep a 90-day operational checkpoint, not a churn label.** Before spending money on discounts, measure how often customers return later without attributing that behavior to a campaign.

## What the historical data supports

Among 4,933 buyers in 18 fully followed entry months, 2,296 returned within 90 days. Of the 2,637 who had not returned by then, 781 made their next observed purchase by day 180 (**29.62%**). This is a conditional descriptive rate, not an untreated control rate. Prior promotional exposure is unknown. A campaign claiming credit for every subsequent purchase would have no credible counterfactual.

Reproduce in DuckDB from the repository root:

```sql
with matched as (
  select cohort, buyers,
         max(repeaters) filter (days = 90) as d90,
         max(repeaters) filter (days = 180) as d180
  from read_csv_auto('windows.csv')
  group by cohort, buyers
  having d180 is not null
)
select sum(buyers - d90) as at_risk, sum(d180 - d90) as later_returns,
       round(100.0 * sum(d180 - d90) / sum(buyers - d90), 2) as conditional_pct
from matched;
```

### Why not compare every available month?

The 90-day estimate covers 21 cohorts, the 180-day estimate only 18. On those same 18 cohorts the cumulative share rises from 46.54% to 62.38%, a **15.83 percentage point** difference calculated from unrounded counts. Longer exposure makes additional purchases observable. It is not a treatment effect. The day-90 and day-180 measurements are paired, not independent samples.

Excluding the opening month shifts the primary 90-day rate from 46.90% to 43.69%. The first month includes buyers whose earlier orders cannot be observed. Missing customer IDs, wholesale purchasing cycles and the 2009–2011 UK retailer context also limit generalization. Validate again with recent customer data before making a decision.

## Proposed experiment — not executed

- **Population:** in a current first-party system, buyers with marketing permission and no qualifying repeat by elapsed day 90. Freeze eligibility before assignment. Do not contact anyone in the UCI data.
- **Assignment:** randomize customers 1:1 within entry month and prior basket-value bands. Control receives business as usual; treatment receives one non-discount reminder after day 90. Keep assignment fixed across channels and log contamination.
- **Primary outcome:** at least one qualifying repeat in (90, 180] days. Compare proportions by intention to treat, including undelivered messages. Report absolute percentage-point difference and a 95% confidence interval accounting for stratification.
- **Before launch:** estimate baseline from a recent holdout, pre-register the minimum commercially meaningful difference, power at 80%, two-sided 5% alpha, required sample and stopping rule. Do not use the historical 29.62% as a guaranteed control rate.
- **Guardrails:** unsubscribe and complaint rates, returns and contribution after fulfillment and messaging costs. Define stop thresholds in advance. Check assignment balance and missing outcomes. Wait for complete follow-up before primary analysis; do not repeatedly test for significance.
- **Decision:** expand only if the effect is commercially meaningful, uncertainty acceptable and guardrails met. Margins, costs, consent and treatment histories are absent here. No ROI or incremental sales are claimed.
