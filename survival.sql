-- Each buyer leaves the risk set exactly once, at first repeat or administrative cutoff.
-- Never truncate to calendar days before forming ties. Counts, not identifiers, leave SQL.
create or replace temp table risk_steps as
with exits as (
    select coalesce(next_at,observed_through) - first_at as elapsed,
           next_at is not null as event,
           cohort + interval '1 month' + interval '180 days' <= observed_through as matched
    from outcomes cross join bounds
), ties as (
    select elapsed, count(*) filter (where event) as events,
           count(*) filter (where not event) as censored,
           count(*) filter (where matched and event) as matched_events,
           count(*) filter (where matched) as matched_exits
    from exits group by elapsed
)
select *, sum(events + censored) over (order by elapsed desc rows unbounded preceding) as at_risk,
       sum(matched_exits) over () as matched_total
from ties;
