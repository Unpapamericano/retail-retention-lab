# Power BI handoff | aggregate-only

Import `windows.csv` as **Windows** via Text/CSV. Set `cohort` to Date (ISO month start), `days`, `buyers` and `repeaters` to Whole Number. Grain: one fully followed entry month × one cumulative horizon. No buyer IDs or raw workbook are required. The table is already aggregated; do not sum buyers across horizons or average monthly rates.

## Star schema and refresh

Import [calendar.csv](calendar.csv) as **Calendar** (1,095 unique daily dates, 2009–2011) and [horizons.csv](horizons.csv) as **Horizon** (4 numeric keys). Mark Calendar as a date table on `calendar_date`. Use one-to-many, single-direction relationships from Calendar[calendar_date] to Windows[cohort] and Horizon[days] to Windows[days]. Keep the 84-row fact at month-start × horizon. The dates are **entry months**, not order dates. Use Calendar[year_month] for the axis, not arbitrary days. Sort Horizon[horizon_name] by Horizon[days]. No many-to-many link or customer table is needed. Keep survival.csv disconnected: its risk sets are overlapping and non-additive.

Power Query example, with a text parameter `LabPath` pointing at the local folder, without a trailing slash:

```powerquery
let
  Source = Csv.Document(File.Contents(LabPath & "/windows.csv"), [Delimiter=",", Encoding=65001]),
  Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
  Typed = Table.TransformColumnTypes(Headers, {{"cohort", type date}, {"days", Int64.Type}, {"buyers", Int64.Type}, {"repeaters", Int64.Type}}, "en-CA")
in Typed
```

Use a single-select `Horizon[days]` slicer (default 90), a cohort line chart and a matrix of cohort rows × days columns. Disable matrix row totals across days; missing cells are blank, not zero. To reproduce the matched panel, filter cohorts to those with a 180-day row (December 2009–May 2011 in this extract). Use a separate card for the denominator.

Proposed DAX, **not executed in Power BI**:

```dax
Eligible Buyers = IF(HASONEVALUE('Horizon'[days]), SUM('Windows'[buyers]))
```

```dax
Returning Buyers = IF(HASONEVALUE('Horizon'[days]), SUM('Windows'[repeaters]))
```

```dax
Repeat Rate = DIVIDE([Returning Buyers], [Eligible Buyers])
```

```dax
Repeat Rate Previous Month =
IF(HASONEVALUE('Calendar'[year_month]),
   CALCULATE([Repeat Rate], DATEADD('Calendar'[calendar_date], -1, MONTH)))
```

```dax
Repeat Rate Change pp =
VAR Prior = [Repeat Rate Previous Month]
RETURN IF(NOT ISBLANK(Prior) && NOT ISBLANK([Repeat Rate]), 100 * ([Repeat Rate] - Prior))
```

These time comparisons are for complete single months at one selected horizon. The dimension guard prevents a misleading total even when a late cohort has only one available fact row. Import Calendar and Horizon with the same Text/CSV steps: `calendar_date` = Date, `calendar_year`, `calendar_quarter`, `month_number`, `days` = Whole Number, `is_month_start` = True/False and both display labels = Text. Keep all relationships active, single direction. See [field definitions](docs/data-dictionary.md) and [all eight expected weighted results](docs/methodology.md). All DAX and M are proposals, not executed in Power BI. The SQL view and exported keys are checked by the Python pipeline.

Format Repeat Rate as Percentage with two decimals. After `python analyze.py`, refresh and check 90 days: 5,249 / 2,462 / 46.90% (eligible / returning / rate). Matched 90 days: 4,933 / 2,296 / 46.54%. A 180-day cohort beyond May 2011 should have no cell. No PBIX or deployment is included.
