"""Time to first repeat, at exact observed durations, released as 30-day summaries."""

import csv
from datetime import timedelta
from math import isclose

from acquire import ROOT

FIELDS = (
    "start_day",
    "end_day",
    "at_risk",
    "events",
    "censored",
    "km_next_30",
    "km_cumulative",
    "matched_at_risk",
    "matched_events",
)


def estimate(steps):
    """Use (start, end] intervals. A zero-duration censor is removed before day 1."""
    if not steps:
        raise ValueError("No buyers")
    risk, matched = steps[0][-2:]
    pos = 0
    if steps[0][0] == timedelta(0):
        if steps[0][1] != 0:
            raise ValueError("Repeat at time zero")
        risk -= steps[0][2]
        pos += 1
    survival = 1.0
    result = []
    for start in range(0, 180, 30):
        end = start + 30
        before = risk
        events = lost = observed = 0
        conditional = 1.0
        if risk <= 0 or matched <= 0:
            raise ValueError("No support at this landmark")
        while pos < len(steps) and steps[pos][0] <= timedelta(days=end):
            _, d, c, m, n, _ = steps[pos]
            if n != risk or d + c > risk or m > d:
                raise ValueError("Inconsistent population at risk")
            # Events precede censoring at equal times; both leave before the next time.
            conditional *= 1 - d / risk
            risk -= d + c
            events += d
            lost += c
            observed += m
            pos += 1
        if not risk and conditional > 0:
            raise ValueError("Observation ended before the target horizon")
        survival *= conditional
        result.append(
            dict(
                zip(
                    FIELDS,
                    (
                        start,
                        end,
                        before,
                        events,
                        lost,
                        round(1 - conditional, 10),
                        round(1 - survival, 10),
                        matched,
                        observed,
                    ),
                    strict=True,
                )
            )
        )
        matched -= observed
    return result


def publish(con, out=ROOT):
    con.execute((ROOT / "survival.sql").read_text())
    rows = estimate(
        con.execute("""select elapsed,events,censored,matched_events,
        at_risk::bigint,matched_total::bigint from risk_steps order by elapsed""").fetchall()
    )
    # Independent risk audit against the original durations rather than the grouped exit table.
    for r in rows:
        n, m, d = con.execute(
            """select count(*) filter(where coalesce(next_at,observed_through)>first_at+lo),
            count(*) filter(where complete and (next_at is null or next_at>first_at+lo)),
            count(*) filter(where complete and next_at>first_at+lo and next_at<=first_at+hi)
            from (select *, cohort+interval '1 month'+interval '180 days'<=observed_through as complete,
                ? * interval '1 day' as lo, ? * interval '1 day' as hi from outcomes cross join bounds)""",
            [r["start_day"], r["end_day"]],
        ).fetchone()
        if (n, m, d) != (r["at_risk"], r["matched_at_risk"], r["matched_events"]):
            raise ValueError("Direct landmark query disagrees with event table")
    with (out / "survival.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def load_curve(matrix, out=ROOT):
    with (out / "survival.csv").open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Unexpected public columns")
        rows = [
            {k: float(v) if k.startswith("km_") else int(v) for k, v in row.items()}
            for row in reader
        ]
    matched = [r for r in matrix if 180 in r]
    remaining = sum(r["buyers"] for r in matched)
    expected_risk = None
    survival = 1.0
    for end, row in zip(range(30, 181, 30), rows, strict=True):
        if (row["start_day"], row["end_day"]) != (end - 30, end):
            raise ValueError("Invalid landmark")
        n = row["at_risk"]
        if n < remaining or (expected_risk is not None and n != expected_risk):
            raise ValueError("Unexpected size of risk set")
        expected_risk = n - row["events"] - row["censored"]
        if not (
            0 <= row["matched_events"] <= row["events"] <= n
            and 0 <= row["censored"] <= n - row["events"]
        ):
            raise ValueError("Invalid exits")
        if (
            remaining != row["matched_at_risk"]
            or remaining <= 0
            or row["matched_events"] > remaining
        ):
            raise ValueError("Inconsistent matched population")
        remaining -= row["matched_events"]
        if end in matched[0] and remaining != sum(r["buyers"] - r[end] for r in matched):
            raise ValueError("Mismatch against fixed-cohort dashboard")
        survival *= 1 - row["km_next_30"]
        if not 0 <= row["km_next_30"] <= 1 or not isclose(
            1 - survival, row["km_cumulative"], abs_tol=1e-8
        ):
            raise ValueError("Invalid product-limit identity")
    return rows
