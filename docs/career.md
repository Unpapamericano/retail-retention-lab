# Portfolio and interview notes

**CV (English):** Built a reproducible Python/DuckDB retention study on 1.07M retail transaction lines. Reconciled cohort and survival metrics, quantified overlap and customer concentration, and rejected operational use of a poorly calibrated temporal holdout model. Delivered an accessible offline dashboard, aggregate BI inputs and a checksum-verified release.

**Lebenslauf:** Reproduzierbare Kundenbindungsanalyse mit Python und DuckDB auf Basis von 1,07 Mio. Transaktionszeilen. Kohorten- und Überlebensanalyse unabhängig geprüft, Datenüberlappungen und Umsatzkonzentration quantifiziert sowie ein Prognosemodell anhand eines zeitlichen Testsatzes für den operativen Einsatz verworfen. Offline-Dashboard und aggregierte Power-BI-Datenbasis bereitgestellt.

## Kurzpräsentation (ca. 90 Sekunden)

„Ausgangspunkt war eine Geschäftsfrage: Ist ein Kunde verloren, wenn er 90 Tage nicht bestellt? Ich habe dafür über eine Million Transaktionszeilen eines britischen Händlers ausgewertet. Zuerst musste ich klären, was überhaupt als Bestellung zählt. Mehrere Positionen auf derselben Rechnung sind kein Wiederkauf, und die beiden Tabellenblätter überlappen sich. Deshalb habe ich Rechnungen je Kunde zusammengeführt und alle Kohortenzahlen zusätzlich in Python geprüft.

In den vollständig beobachteten 90-Tage-Kohorten kauften 46,90 Prozent erneut. Für die operative Entscheidung war aber eine andere Gruppe entscheidend: Von 2.637 Käufern ohne Wiederkauf bis Tag 90 kamen 781 bis Tag 180 zurück. Eine spätere Bestellung ist also kein Beleg dafür, dass eine Erinnerung gewirkt hat. Auch der Durchschnittswert ist mit Vorsicht zu lesen: Rund ein Prozent der Käufer trägt knapp ein Drittel des bereinigten positiven Bestellwerts bei.

Schließlich habe ich ein einfaches Modell an späteren Kohorten getestet. Es sagte mehr Rückkehrer voraus, als tatsächlich zurückkamen. Statt ein komplexeres Modell auf demselben Testsatz zu optimieren, empfehle ich einen kontrollierten Versuch. Die Definitionen, Unsicherheiten und aggregierten Ergebnisse lassen sich im Dashboard und anhand der SQL-Abfragen nachvollziehen.“

## Twenty reviewer questions

1. **Why are there two 90-day rates?** 46.90% uses all 21 mature cohorts. 46.54% uses only the 18 also mature at 180 days; the latter avoids a changing population across horizons.
2. **Why not average cohort percentages?** That weights a 76-buyer month like a 955-buyer month. Sum repeaters and buyers separately.
3. **Is 29.62% an uplift estimate?** No. It is 781 later repeaters / 2,637 buyers still waiting at day 90. Assignment and treatment exposure are unknown.
4. **What constitutes an event?** A positive-quantity, positive-price identified, non-cancellation invoice strictly later than the buyer's first eligible timestamp.
5. **How are simultaneous invoices treated?** Distinct invoice keys count for frequency; equal timestamps do not establish chronological repeat.
6. **What does an empty matrix cell mean?** Insufficient complete monthly follow-up, not a zero probability.
7. **What is left truncation here?** Purchases before the workbook start are invisible. Removing the opening month lowers the pooled rate to 43.69%; it does not restore missing history.
8. **Why not impute anonymous buyers?** Anonymous lines cannot be linked reliably across orders; 22.77% missing lines is not a missing-customer rate.
9. **How do overlapping sheets affect spend?** Keep the maximum per-sheet multiplicity of each projected tuple; gross falls by £311,878. Equal projected tuples are not proof of duplicate source IDs.
10. **Why is retention unchanged by that rule?** Each distinct invoice and its earliest timestamp survive; first/next events, risk sets and horizon numerators therefore survive.
11. **Why use Kaplan–Meier?** Late entrants can contribute observed time until event or censoring. Estimates still assume non-informative censoring, threatened by seasonality.
12. **Are the Wilson limits data-quality bounds?** No. They describe a binomial model, not uncertainty from missing identities or customer mix.
13. **What does RFM mean here?** Recency at watermark; one vs multiple invoices; historical positive spend below vs at/above the buyer median. These are descriptive cells, not targeting scores.
14. **Why not call gross spend CLV?** No future net margin, linked refunds or acquisition costs are available. Gross contribution is not predicted value.
15. **How was temporal leakage prevented?** First-basket breadth only; one row per buyer; a three-month entry gap; all training labels matured before the first holdout score date.
16. **Why reject a lower Brier score?** The paired difference is −0.002259; six-month resampling spans zero and the model overpredicts returns. Neither probability nor rank establishes response to treatment.
17. **Why not train gradient boosting next?** No business case for more complexity; tuning on the holdout would weaken the evidence. Obtain new temporal data first.
18. **How can a BI total be wrong?** Adding buyers across cumulative horizons double-counts them. The DAX guard requires one horizon and divides summed counts.
19. **What is independently verified?** Python regroups source projections outside cohort SQL and separately checks monetary and segment values with Decimal. Both still depend on the same workbook and parser.
20. **How would you release or roll back?** Build a reviewed allow-listed snapshot; verify manifest and ZIP; atomically switch the local release pointer. Retain the previous verified version; Pages deployment is separate and requires approval.
