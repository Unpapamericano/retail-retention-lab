-- Input: lines(sheet, customer_id, invoice, purchased_at, quantity, price, stock_code).
-- Inclusive data watermark, independent of the purchase filter.
create or replace temp view bounds as
select max(purchased_at) as observed_through from lines;

create or replace temp view eligible_lines as
select sheet, trim(customer_id) as customer_id, upper(trim(invoice)) as invoice, purchased_at, stock_code
from lines
where nullif(trim(customer_id), '') is not null
  and nullif(trim(invoice), '') is not null
  and upper(trim(invoice)) not like 'C%'
  and quantity > 0 and price > 0 and purchased_at is not null;

-- Collapse invoice lines across both sheets, not just within sheets.
create or replace temp table purchases as
select customer_id, invoice, min(purchased_at) as purchased_at,
       count(distinct sheet) as sheet_count,
       count(distinct purchased_at) as timestamp_count
from eligible_lines group by customer_id, invoice;

create or replace temp table outcomes as
with starts as (
    select customer_id, min(purchased_at) as first_at
    from purchases group by customer_id
), next_purchase as (
    select s.customer_id, s.first_at,
           min(p.purchased_at) filter (where p.purchased_at > s.first_at) as next_at
    from starts s join purchases p using (customer_id)
    group by s.customer_id, s.first_at
)
select customer_id, first_at, next_at, date_trunc('month', first_at)::date as cohort,
       first_at + interval '90 days' <= observed_through as mature,
       coalesce(next_at <= first_at + interval '90 days', false) as repeated
from next_purchase cross join bounds;

-- Keep coverage visible; never treat unobservable outcomes as non-repeaters.
create or replace temp table coverage as
select cohort, count(*) as identified_starters,
       count(*) filter (where mature) as eligible_customers,
       count(*) filter (where mature and repeated) as repeat_customers,
       cohort + interval '1 month' + interval '90 days' <= b.observed_through as full_month
from outcomes cross join bounds b group by cohort, b.observed_through;

create or replace temp view retention as
select cohort, eligible_customers, repeat_customers,
       round(100.0 * repeat_customers / nullif(eligible_customers, 0), 2) as repeat_pct
from coverage where full_month and eligible_customers > 0 order by cohort;

-- Long format for BI. Omit whole cohort/window cells with incomplete follow-up.
create or replace temp view windows as
select cohort, days, count(*) as buyers,
       count(*) filter (where next_at <= first_at + days * interval '1 day') as repeaters
from outcomes cross join bounds cross join (values (30), (60), (90), (180)) h(days)
where cohort + interval '1 month' + days * interval '1 day' <= observed_through
group by cohort, days;
