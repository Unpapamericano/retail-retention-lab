"""Fail closed on broken event grains; report exclusions with explicit precedence."""

import json
from pathlib import Path

import duckdb


def rule(
    key: str, expected: str, observed: int, affected: int, severity: str, remediation: str
) -> dict:
    return dict(
        rule_id=key,
        expected=expected,
        observed=observed,
        affected_records=affected,
        severity=severity,
        status="FAIL" if affected else "PASS",
        remediation=remediation,
    )


def audit(con: duckdb.DuckDBPyConnection, failure_path: Path | None = None) -> dict:
    groups = dict(
        con.execute("""
        select case when nullif(trim(customer_id),'') is null then 'missing_customer'
                    when nullif(trim(invoice),'') is null then 'missing_invoice'
                    when starts_with(upper(trim(invoice)), 'C') then 'cancellation'
                    when quantity is null or quantity<=0 then 'quantity'
                    when price is null or price<=0 then 'price'
                    else 'eligible' end as reason, count(*) from lines group by reason
        """).fetchall()
    )
    checks = {
        "orphan_cohorts": "select count(*) from windows w anti join calendar_dim c on w.cohort=c.calendar_date",
        "orphan_windows": "select count(*) from windows anti join horizon_dim using(days)",
        "star_join_drift": "select abs((select count(*) from windows)-(select count(*) from monthly_kpis))",
        "duplicate_window_keys": "select count(*)-count(distinct (cohort,days)) from windows",
        "invalid_source": """select count(*) from lines where purchased_at is null or
            not isfinite(purchased_at) or not isfinite(price)""",
        "duplicate_invoice_keys": """select count(*)-count(distinct (customer_id,invoice)) from purchases""",
        "duplicate_outcomes": "select count(*)-count(distinct customer_id) from outcomes",
        "orphan_lines": "select count(*) from eligible_lines anti join purchases using(customer_id,invoice)",
        "orphan_orders": "select count(*) from purchases anti join outcomes using(customer_id)",
        "orphan_outcomes": "select count(*) from outcomes anti join purchases using(customer_id)",
        "invalid_repeat": "select count(*) from outcomes where next_at <= first_at",
        "cross_window_errors": """select count(*) from windows where buyers is null
            or repeaters is null or repeaters<0 or repeaters>buyers or buyers<=0""",
        "unbalanced_coverage": """select abs((select coalesce(sum(identified_starters), 0)
              from coverage) - (select count(*) from outcomes))""",
    }
    failures = {name: con.execute(sql).fetchone()[0] for name, sql in checks.items()}
    failures["unbalanced_filter"] = abs(
        groups.get("eligible", 0) - con.execute("select count(*) from eligible_lines").fetchone()[0]
    )
    rules = [
        rule(
            key,
            f"Zero violations: {key.replace('_', ' ')}",
            value,
            value,
            "BLOCKER",
            "Inspect the grain, source values and transformation joins; rebuild before release.",
        )
        for key, value in failures.items()
    ]
    # This is a fixed historical release, not a feed. Marginal counts are a drift sentinel.
    baseline = {"missing_customer": 243007, "eligible": 805549, "cancellation": 18744, "price": 71}
    for key in sorted(groups.keys() | baseline.keys()):
        count = groups.get(key, 0)
        expected = baseline.get(key, 0)
        rules.append(
            rule(
                "pinned_mix_" + key,
                f"{expected} rows on pinned release",
                count,
                abs(count - expected),
                "WARNING",
                "Review the source version and eligibility changes; do not silently rebaseline.",
            )
        )
    missing = groups.get("missing_customer", 0)
    rules.append(
        rule(
            "identity_coverage",
            "All lines linkable for a population-wide estimate",
            missing,
            missing,
            "WARNING",
            "Restrict interpretation to identified buyers. Do not impute identity.",
        )
    )
    rules.append(
        rule(
            "source_volume",
            "Historical snapshot; no live freshness SLA",
            sum(groups.values()),
            0,
            "INFORMATION",
            "A new release requires explicit watermark and hash review.",
        )
    )
    result = {
        "line_disposition": dict(sorted(groups.items())),
        "violations": failures,
        "rules": rules,
    }
    if any(v != 0 for v in failures.values()):
        if failure_path is not None:
            failure_path.write_text(json.dumps(result, indent=2), encoding="utf8")
        raise ValueError(f"Quality gate failed: {failures}")
    return result
