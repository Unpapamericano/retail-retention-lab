"""Independent Python reference for published behavioral metrics; no SQL, no ID output."""

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import pairwise
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from acquire import DATA, ROOT, acquire
from analyze import extract


def verify() -> None:
    acquire()
    copies = defaultdict(Counter)
    credit = set()
    watermark = datetime.min
    with (
        TemporaryDirectory(dir=DATA) as stage,
        extract(Path(stage) / "projection.csv").open(encoding="utf8", newline="") as f,
    ):
        for row in csv.DictReader(f):
            c, i = row["customer_id"].strip(), row["invoice"].strip().upper()
            t = datetime.fromisoformat(row["purchased_at"])
            watermark = max(watermark, t)
            if i.startswith("C"):
                credit.add(c)
            q, p = Decimal(row["quantity"] or "0"), Decimal(row["price"] or "0")
            if c and i and not i.startswith("C") and p > 0 and q > 0:
                copies[c, i, t, row["stock_code"], q, p][row["sheet"]] += 1
    dates = defaultdict(dict)
    money = Counter()
    raw_money = Counter()
    invoice_raw = Counter()
    invoice_adj = Counter()
    affected_invoices = set()
    gross = Decimal(0)
    overlaps = 0
    bulk_dates = set()
    for (c, i, t, _, q, p), counts in copies.items():
        dates[c][i] = min(t, dates[c].get(i, t))
        money[c] += q * p * max(counts.values())
        raw_money[c] += q * p * sum(counts.values())
        invoice_raw[c, i] += q * p * sum(counts.values())
        invoice_adj[c, i] += q * p * max(counts.values())
        if len(counts) > 1:
            affected_invoices.add((c, i))
        gross += q * p * sum(counts.values())
        overlaps += sum(counts.values()) - max(counts.values())
        if q >= 100:
            bulk_dates.add((c, t))
    report = json.loads((ROOT / "behavior.json").read_text())
    totals = report["totals"]
    assert (len(dates), sum(map(len, dates.values())), overlaps) == (
        totals["buyers"],
        totals["invoices"],
        totals["overlap_lines"],
    )
    assert (float(round(sum(money.values()), 2)), float(round(gross, 2))) == (
        totals["gross_gbp"],
        totals["unadjusted_gbp"],
    )
    cutoff = median(money.values())
    raw_cutoff = median(raw_money.values())
    segments = defaultdict(lambda: [0, Decimal(0)])
    raw_segments = defaultdict(lambda: [0, Decimal(0)])
    moved = 0
    gaps = []
    sensitivity = defaultdict(lambda: [0, 0])
    opening = min(min(d.values()) for d in dates.values()).strftime("%Y-%m")
    for c, orders in dates.items():
        times = sorted(set(orders.values()))
        first = times[0]
        last = times[-1]
        month = first.strftime("%Y-%m")
        gaps.extend((b - a).total_seconds() / 86400 for a, b in pairwise(times))
        cell = (
            "Within 90 days" if (watermark.date() - last.date()).days <= 90 else "Over 90 days",
            "One invoice" if len(orders) == 1 else "Multiple invoices",
            "At/above median" if money[c] >= cutoff else "Below median",
        )
        segments[cell][0] += 1
        segments[cell][1] += money[c]
        raw_cell = (*cell[:2], "At/above median" if raw_money[c] >= raw_cutoff else "Below median")
        moved += raw_cell != cell
        raw_segments[raw_cell][0] += 1
        raw_segments[raw_cell][1] += raw_money[c]

        next_month = (first.date().replace(day=1) + timedelta(days=32)).replace(day=1)
        if next_month + timedelta(days=90) <= watermark.date():
            for label, include in [
                ("Reference", True),
                ("Without opening month", month != opening),
                ("Without entry bulk", (c, first) not in bulk_dates),
                ("Without recorded credit", c not in credit),
            ]:
                if include:
                    sensitivity[label][0] += 1
                    sensitivity[label][1] += len(times) > 1 and times[1] - first <= timedelta(
                        days=90
                    )
    assert {s["label"]: [s["buyers"], s["repeaters"]] for s in report["sensitivity"]} == dict(
        sensitivity
    )
    assert {
        (s["r"], s["f"], s["m"]): (s["buyers"], s["gross_gbp"]) for s in report["segments"]
    } == {k: (n, float(round(m, 2))) for k, (n, m) in segments.items()}
    assert (len(gaps), round(median(gaps), 2)) == (
        report["intervals"]["intervals"],
        report["intervals"]["median_days"],
    )
    top = sum(sorted(money.values(), reverse=True)[: (len(money) + 99) // 100])
    assert float(round(100 * top / sum(money.values()), 2)) == totals["top_one_pct_share"]
    raw_top = sum(sorted(raw_money.values(), reverse=True)[: (len(money) + 99) // 100])
    maxima = defaultdict(lambda: [Decimal(0), Decimal(0)])
    for (c, i), value in invoice_raw.items():
        pair = maxima[dates[c][i].strftime("%Y-%m")]
        pair[0] = max(pair[0], value)
        pair[1] = max(pair[1], invoice_adj[c, i])
    impact = dict(
        extra_copies=overlaps,
        affected_buyers=len({c for c, _ in affected_invoices}),
        affected_invoices=len(affected_invoices),
        convention="All pairs are [unadjusted, adjusted]. Cohort membership and event timestamps do not change.",
        gross_gbp=[float(gross), float(sum(money.values()))],
        aov_gbp=[float(round(gross / len(invoice_raw), 2)), totals["aov_gbp"]],
        top_share_pct=[float(round(100 * raw_top / gross, 2)), totals["top_one_pct_share"]],
        median_spend_gbp=[float(raw_cutoff), float(cutoff)],
        reassigned_buyers=moved,
        segments=[
            dict(
                recency=k[0],
                frequency=k[1],
                spend=k[2],
                buyers=[raw_segments[k][0], segments[k][0]],
                gross_gbp=[float(round(raw_segments[k][1], 2)), float(round(segments[k][1], 2))],
            )
            for k in sorted(segments)
        ],
        changed_monthly_invoice_max_gbp={
            m: list(map(float, pair)) for m, pair in sorted(maxima.items()) if pair[0] != pair[1]
        },
    )
    path = ROOT / "overlap.json"
    if "--write-overlap" in sys.argv:
        path.write_text(json.dumps(impact, indent=2) + "\n")
    elif json.loads(path.read_text()) != impact:
        raise ValueError("Overlap evidence has drifted")
    print("Independent event, value, segment, concentration, gap and sensitivity checks passed.")


if __name__ == "__main__":
    verify()
