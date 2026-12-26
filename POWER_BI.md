# Power BI handoff | aggregate-only

Import `windows.csv` as **Windows** via Text/CSV. Set `cohort` to Date (ISO month start), `days`, `buyers` and `repeaters` to Whole Number. Grain: one fully followed entry month × one cumulative horizon. No buyer IDs or raw workbook are required. The table is already aggregated; do not sum buyers across horizons or average monthly rates.

Use a single-select `days` slicer (default 90), a cohort line chart and a matrix of cohort rows × days columns. Disable matrix row totals across days; missing cells are blank, not zero. To reproduce the matched panel, filter cohorts to those with a 180-day row (December 2009–May 2011 in this extract). Use a separate card for the denominator.

Proposed DAX, **not executed in Power BI**:

```dax
Eligible Buyers = IF(HASONEVALUE('Windows'[days]), SUM('Windows'[buyers]))
```

```dax
Returning Buyers = IF(HASONEVALUE('Windows'[days]), SUM('Windows'[repeaters]))
```

```dax
Repeat Rate = DIVIDE([Returning Buyers], [Eligible Buyers])
```

Format Repeat Rate as Percentage with two decimals. After `python analyze.py`, refresh and check 90 days: 5,249 / 2,462 / 46.90% (eligible / returning / rate). Matched 90 days: 4,933 / 2,296 / 46.54%. A 180-day cohort beyond May 2011 should have no cell. No PBIX or deployment is included.
