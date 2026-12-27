"""Historical, aggregate-only diagnostics. No buyer scores or IDs leave DuckDB."""

from pathlib import Path

import duckdb


def records(con, sql):
    cur = con.execute(sql)
    keys = [c[0] for c in cur.description]
    return [dict(zip(keys, row, strict=True)) for row in cur.fetchall()]


def describe(con: duckdb.DuckDBPyConnection) -> dict:
    con.execute(Path(__file__).with_suffix(".sql").read_text())
    mismatch = con.execute("""select count(*) from purchases full join order_values using(customer_id,invoice)
      where purchases.purchased_at is distinct from order_values.at_time""").fetchone()[0]
    if mismatch:
        raise ValueError("Overlap treatment changed customer-invoice events")
    totals = records(
        con,
        """select count(*) buyers, sum(frequency)::int invoices, round(sum(monetary),2)::double gross_gbp,
      round(sum(unadjusted),2)::double unadjusted_gbp, sum(overlap_lines)::int overlap_lines,
      round(sum(monetary)/sum(frequency),2) aov_gbp,round(avg(frequency),3) invoices_per_buyer,
      round(100*sum(monetary) filter(where rn<=ceil(n*.01))/sum(monetary),2) top_one_pct_share,
      median(recency) median_recency_days from (select *,row_number() over(order by monetary desc,customer_id) rn,
      count(*) over() n from behavior)""",
    )[0]
    gaps = records(
        con,
        """with distinct_times as (select distinct customer_id,at_time from order_values), gaps as
      (select epoch(at_time-lag(at_time) over(partition by customer_id order by at_time))/86400 gap from distinct_times)
      select count(gap) intervals, round(median(gap),2) median_days from gaps""",
    )[0]
    segments = records(
        con,
        """with labeled as (select *, case when recency<=90 then 'Within 90 days' else 'Over 90 days' end r,
      case when frequency=1 then 'One invoice' else 'Multiple invoices' end f,
      case when monetary>=median(monetary) over() then 'At/above median' else 'Below median' end m from behavior)
      select r,f,m,count(*) buyers,round(sum(monetary),2)::double gross_gbp from labeled group by all order by r,f,m""",
    )
    sensitivity = records(
        con,
        """select label,count(*) buyers,count(*) filter(where next_at<=first_at+interval '90 days') repeaters
      from behavior cross join bounds cross join (values ('Reference'),('Without opening month'),('Without entry bulk'),('Without recorded credit')) v(label)
      where cohort+interval '1 month'+interval '90 days'<=observed_through and
      case label when 'Without opening month' then cohort>(select min(cohort) from behavior)
        when 'Without entry bulk' then not entry_bulk when 'Without recorded credit' then not has_credit else true end
      group by label order by label""",
    )
    monthly = records(
        con,
        """with m as (select strftime(purchased_at,'%Y-%m') as month,count(*) lines,
      count(*) filter(where nullif(trim(customer_id),'') is null) anonymous,
      count(*) filter(where starts_with(upper(trim(invoice)),'C')) credit,
      count(*) filter(where quantity is null or quantity<=0) nonpositive_or_missing_qty
      from lines group by month), v as (select strftime(at_time,'%Y-%m') as month,
      sum(overlap_lines)::int overlap_lines, round(max(gross),2)::double largest_invoice_gbp from order_values group by month)
      select * from m join v using(month) order by month""",
    )
    if (
        sum(s["buyers"] for s in segments) != totals["buyers"]
        or abs(sum(s["gross_gbp"] for s in segments) - totals["gross_gbp"]) > 0.05
    ):
        raise ValueError("Segment totals do not reconcile")
    return dict(
        totals=totals, intervals=gaps, segments=segments, sensitivity=sensitivity, monthly=monthly
    )
