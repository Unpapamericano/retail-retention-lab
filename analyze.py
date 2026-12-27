"""Rebuild local aggregates from the pinned workbook. No raw customer exports."""

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

import duckdb
from python_calamine import CalamineWorkbook

from acquire import BOOK, DATA, ROOT, acquire
from behavior import describe
from contracts import audit
from evaluate import experiment
from report import build
from survival import publish

HEADERS = [
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
]
EXPECTED = {"Year 2009-2010": 525461, "Year 2010-2011": 541910}
SQL = ROOT / "retention.sql"


def code(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip() if value is not None else ""


def extract(path):
    # Keep only the fields needed for event eligibility and the entry basket.
    counts = {}
    with (
        CalamineWorkbook.from_path(str(BOOK)) as book,
        path.open("w", newline="", encoding="utf8") as f,
    ):
        writer = csv.writer(f)
        writer.writerow(
            ["sheet", "customer_id", "invoice", "purchased_at", "quantity", "price", "stock_code"]
        )
        for name in book.sheet_names:
            rows = iter(book.get_sheet_by_name(name).iter_rows())
            if next(rows) != HEADERS:
                raise ValueError(f"Unexpected schema in {name}")
            counts[name] = 0
            for invoice, stock, _, qty, ts, price, customer, _ in rows:
                if not isinstance(ts, datetime):
                    raise ValueError(f"Invalid timestamp in {name} row {counts[name] + 2}")
                writer.writerow(
                    [name, code(customer), code(invoice), ts.isoformat(), qty, price, code(stock)]
                )
                counts[name] += 1
    if counts != EXPECTED:
        raise ValueError(f"Unexpected data rows: {counts}")
    return path


def reconcile(con):
    # No SQL filter or grouping shared with the event model.
    orders = {}
    cursor = con.execute("select customer_id,invoice,purchased_at,quantity,price from lines")
    while rows := cursor.fetchmany(20000):
        for customer, invoice, stamp, qty, price in rows:
            customer = (customer or "").strip()
            invoice = (invoice or "").strip().upper()
            if not customer or not invoice or invoice.startswith("C") or not stamp:
                continue
            if not (qty and qty > 0 and price and price > 0):
                continue
            invoices = orders.setdefault(customer, {})
            invoices[invoice] = min(invoices.get(invoice, stamp), stamp)
    end = con.execute("select observed_through from bounds").fetchone()[0]
    reference = {}
    windows = {}
    for invoices in orders.values():
        dates = sorted(set(invoices.values()))
        first = dates[0]
        key = first.date().replace(day=1)
        counts = reference.setdefault(key, [0, 0, 0])
        counts[0] += 1
        next_month = (key + timedelta(days=32)).replace(day=1)
        for days in (30, 60, 90, 180):
            if next_month + timedelta(days=days) <= end.date():
                totals = windows.setdefault((key, days), [0, 0])
                totals[0] += 1
                totals[1] += int(len(dates) > 1 and dates[1] - first <= timedelta(days=days))
        limit = first + timedelta(days=90)
        if limit <= end:
            counts[1] += 1
            counts[2] += int(len(dates) > 1 and dates[1] <= limit)
    sql = {
        month: [n, eligible, repeat]
        for month, n, eligible, repeat in con.execute(
            "select * exclude(full_month) from coverage"
        ).fetchall()
    }
    actual = {(m, d): [n, k] for m, d, n, k in con.execute("select * from windows").fetchall()}
    if actual != windows:
        raise ValueError("Python and SQL disagree on window counts")
    if reference != sql:
        raise ValueError("Python and SQL disagree on monthly counts")


def main():
    start, cpu = perf_counter(), process_time()
    stages = {}
    last = start

    def mark(name: str):
        nonlocal last
        now = perf_counter()
        stages[name] = round(now - last, 6)
        last = now

    meta = acquire()
    mark("verify_source")
    with (
        TemporaryDirectory(dir=DATA) as stage,
        duckdb.connect(":memory:", config={"threads": 2}) as con,
    ):
        out = Path(stage)
        with TemporaryDirectory(dir=DATA) as temp:
            path = extract(Path(temp) / "projection.csv")
            mark("project_workbook")
            con.execute(
                """create table lines as select * from read_csv(?, header=true,
                columns={'sheet':'VARCHAR','customer_id':'VARCHAR','invoice':'VARCHAR',
                         'purchased_at':'TIMESTAMP','quantity':'INTEGER','price':'DOUBLE','stock_code':'VARCHAR'})""",
                [str(path)],
            )
        mark("ingest_projection")
        con.execute(SQL.read_text())
        mark("event_sql")
        stats = con.execute("""select sheet, count(*) as rows, min(purchased_at) as first_at,
            max(purchased_at) as last_at, count(*) filter(where customer_id is null) as no_customer
            from lines group by sheet order by sheet""").fetchall()
        if {s[0]: s[1] for s in stats} != EXPECTED:
            raise ValueError("Imported counts differ from workbook")
        reconcile(con)
        mark("reconcile")
        con.execute((ROOT / "bi.sql").read_text())
        quality = audit(con, DATA / "quality-failure.json")
        mark("quality")
        behavior = describe(con)
        (out / "behavior.json").write_text(json.dumps(behavior, indent=2, allow_nan=False) + "\n")
        mark("behavior")
        backtest = experiment(con, out / "calibration.csv")
        (out / "quality.json").write_text(json.dumps(quality, indent=2) + "\n")
        (out / "backtest.json").write_text(json.dumps(backtest, indent=2) + "\n")
        publish(con, out)
        profile = dict(
            workbook_sha256=meta["workbook_sha256"],
            columns=HEADERS,
            sheets=[
                dict(zip(["name", "rows", "start", "end", "missing_customer"], row, strict=True))
                for row in stats
            ],
        )
        for label, query in {
            "eligible_lines": "select count(*) from eligible_lines",
            "customer_invoices": "select count(*) from purchases",
            "cross_sheet_customer_invoices": "select count(*) from purchases where sheet_count > 1",
            "multiple_timestamp_invoices": "select count(*) from purchases where timestamp_count > 1",
            "identified_buyers": "select count(*) from outcomes",
            "mature_buyers": "select count(*) from outcomes where mature",
            "mature_repeaters": "select count(*) from outcomes where mature and repeated",
        }.items():
            profile[label] = con.execute(query).fetchone()[0]
        for name, query in {
            "calendar": "select * from calendar_dim order by calendar_date",
            "horizons": "select * from horizon_dim order by days",
            "windows": "select cohort, days, buyers, repeaters from monthly_kpis order by cohort, days",
            "retention": "select * from retention order by cohort",
            "coverage": "select * from coverage order by cohort",
            "eligible": """select cohort, full_month, eligible_customers, repeat_customers,
                round(100.0*repeat_customers/eligible_customers,2) as repeat_pct
                from coverage where eligible_customers > 0 order by cohort""",
        }.items():
            with (out / f"{name}.csv").open("w", newline="", encoding="utf8") as f:
                result = con.execute(query)
                writer = csv.writer(f)
                writer.writerow([col[0] for col in result.description])
                writer.writerows(result.fetchall())
        text = json.dumps(profile, indent=2, default=str)
        (out / "profile.json").write_text(text + "\n")
        build(out)
        for item in out.iterdir():
            item.replace(ROOT / item.name)
        mark("model_survival_export_render")
        timings = dict(
            stages_s=stages,
            elapsed_s=round(perf_counter() - start, 6),
            cpu_s=round(process_time() - cpu, 6),
        )
        print(json.dumps({"event": "pipeline_complete", **timings}))
        print(text)
        print("SQL and Python monthly counts agree.")
        print(
            con.execute(
                "select count(*),sum(eligible_customers),sum(repeat_customers) from retention"
            ).fetchone()
        )


if __name__ == "__main__":
    main()
