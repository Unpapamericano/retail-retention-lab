-- Public star: keep the original windows.csv as the additive-count fact at ONE horizon.
create or replace temp view calendar_dim as
select d::date as calendar_date, year(d) as calendar_year, quarter(d) as calendar_quarter,
       month(d) as month_number, strftime(d, '%Y-%m') as year_month,
       d = date_trunc('month', d) as is_month_start
from generate_series(
 (select date_trunc('year', min(cohort)) from coverage),
 (select date_trunc('year', max(cohort)) + interval '1 year' - interval '1 day' from coverage),
 interval '1 day') t(d);

create or replace temp view horizon_dim as
select distinct days, concat(days, ' days') as horizon_name from windows;

create or replace temp view monthly_kpis as
select w.cohort, c.year_month, h.days, h.horizon_name, w.buyers, w.repeaters,
       w.repeaters::double / w.buyers as repeat_fraction,
       exists(select 1 from windows m where m.cohort=w.cohort and m.days=180) as matched
from windows w join calendar_dim c on c.calendar_date=w.cohort join horizon_dim h using(days);
