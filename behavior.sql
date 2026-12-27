-- Comparable across sheets on projected fields only. Keep the larger sheet multiplicity
-- for each tuple; within-sheet identical lines may represent genuine units.
create or replace temp table matches as
with per_sheet as (
 select trim(customer_id) customer_id, upper(trim(invoice)) invoice, purchased_at,
 stock_code, quantity, price::decimal(18,6) price, sheet, count(*) copies
 from lines where nullif(trim(customer_id),'') is not null and nullif(trim(invoice),'') is not null
 and not starts_with(upper(trim(invoice)),'C') and quantity>0 and price>0
 group by all)
select customer_id,invoice,purchased_at,stock_code,quantity,price,
 sum(copies)::bigint raw_n,max(copies) kept_n from per_sheet group by all;

create or replace temp table order_values as
select customer_id, invoice, min(purchased_at) at_time,
 sum(quantity*price*kept_n) gross, sum(quantity*price*raw_n) unadjusted,
 sum(raw_n-kept_n) overlap_lines from matches group by customer_id,invoice;

create or replace temp table behavior as
with credit as (select distinct trim(customer_id) customer_id from lines where starts_with(upper(trim(invoice)),'C')),
bulk as (select distinct m.customer_id from matches m join outcomes o using(customer_id)
 where m.purchased_at=o.first_at and quantity>=100),
customers as (select customer_id, count(*) frequency, sum(gross) monetary, sum(unadjusted) unadjusted,
 sum(overlap_lines) overlap_lines, date_diff('day',max(at_time),(select observed_through from bounds)) recency
 from order_values group by customer_id)
select c.*, o.first_at,o.next_at,o.cohort,credit.customer_id is not null has_credit,
 bulk.customer_id is not null entry_bulk from customers c join outcomes o using(customer_id)
 left join credit using(customer_id) left join bulk using(customer_id);
