"""Validate the public aggregate contract and generate a self-contained HTML report."""

import csv
import json
from datetime import date

from acquire import ROOT
from evidence import evidence, metadata
from survival import load_curve

DAYS = (30, 60, 90, 180)


def load_rows(out=ROOT):
    with (out / "windows.csv").open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["cohort", "days", "buyers", "repeaters"]:
            raise ValueError("Unexpected public columns")
        rows = [
            (date.fromisoformat(r["cohort"]), int(r["days"]), int(r["buyers"]), int(r["repeaters"]))
            for r in reader
        ]
    return validate(rows)


def validate(rows):
    matrix = {}
    for cohort, days, buyers, repeaters in sorted(rows):
        if cohort.day != 1 or days not in DAYS or not 0 <= repeaters <= buyers or not buyers:
            raise ValueError("Invalid cohort counts")
        row = matrix.setdefault(cohort.isoformat(), {"month": cohort.isoformat(), "buyers": buyers})
        if days in row or row["buyers"] != buyers:
            raise ValueError("Duplicate cell or denominator drift")
        idx = DAYS.index(days)
        if idx and (DAYS[idx - 1] not in row or row[DAYS[idx - 1]] > repeaters):
            raise ValueError("Broken cumulative series")
        row[days] = repeaters
    if not any(180 in row for row in matrix.values()):
        raise ValueError("No comparable cohorts")
    return list(matrix.values())


def build(out=ROOT):
    rows = load_rows(out)
    with (out / "retention.csv").open(newline="") as f:
        expected = [
            (r["cohort"], int(r["eligible_customers"]), int(r["repeat_customers"]))
            for r in csv.DictReader(f)
        ]
    if expected != [(r["month"], r["buyers"], r[90]) for r in rows if 90 in r]:
        raise ValueError("90-day KPI changed")
    template = (ROOT / "dashboard.template.html").read_text(encoding="utf8")
    html = template.replace('"__DATA__"', json.dumps(rows, separators=(",", ":")))
    html = html.replace("<!--METADATA-->", metadata()).replace(
        "<!--EVIDENCE-->", evidence(out, rows)
    )
    html = html.replace("/*DESIGN*/", (ROOT / "lab.css").read_text(encoding="utf8"))
    timing = (ROOT / "timing.template.html").read_text(encoding="utf8")
    timing = timing.replace(
        '"__CURVE__"', json.dumps(load_curve(rows, out), separators=(",", ":"), allow_nan=False)
    )
    html = html.replace("<!--TIMING-->", timing)
    (out / "dashboard.html").write_text(html, encoding="utf8")
    for days in DAYS:
        for mode, threshold in [("available", days), ("matched", 180)]:
            subset = [r for r in rows if threshold in r]
            n = sum(r["buyers"] for r in subset)
            k = sum(r[days] for r in subset)
            print(f"{days} days | {mode}: {len(subset)} cohorts, {k}/{n} ({100 * k / n:.2f}%)")


if __name__ == "__main__":
    build()
