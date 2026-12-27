-- Unit: one person at the day-90 decision point. No line after entry is a feature.
-- Entry-time ties count as one occasion. DISTINCT neutralises repeated lines/overlap.
create or replace temp table landmarks as
with entry as (
    select e.customer_id, count(distinct nullif(trim(e.stock_code), '')) as breadth
    from eligible_lines e join outcomes o using (customer_id)
    where e.purchased_at = o.first_at
    group by e.customer_id
)
select customer_id, cohort, first_at + interval '90 days' as decision_at,
       first_at + interval '180 days' as label_ready_at, breadth,
       coalesce(next_at <= first_at + interval '180 days', false)::integer as returned,
       case when cohort between date '2010-01-01' and date '2010-08-01' then 'train'
            when cohort between date '2010-12-01' and date '2011-05-01' then 'test'
            else 'excluded' end as split
from outcomes join entry using (customer_id) cross join bounds
where cohort + interval '1 month' + interval '180 days' <= observed_through
  and (next_at is null or next_at > first_at + interval '90 days');
