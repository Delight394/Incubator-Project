-- =====================================================================
-- Part E: SQL analysis on the analytics schema
--
-- Business definitions (see docs/data_quality.md):
--   Revenue          = line_revenue of orders NOT 'cancelled' or 'refunded'
--   Lifetime value   = total revenue per customer, same definition
--   Payment success  = successful / (successful + failed + refunded); pending excluded
--   New vs returning = new in the month of a customer's first counted order
--
-- Each query starts with a "QUERY <id>" title line; tests/run_analysis.py
-- uses those lines to split this file.
-- =====================================================================


-- QUERY 1: Monthly revenue and change versus the previous month
-- Query 1 interpretation: Revenue grew from 3.1M in March to a peak of 9.4M in October, the last full month. January (7 customers), November (data ends 23 Nov) and December (6 test-dated orders on 13 Dec) are partial, so their changes are not meaningful; orders per day in November (7.7) were above October (6.7), so there is no evidence of a real decline.
with monthly as (
    select
        make_date(d.year, d.month, 1) as month_start,
        sum(f.line_revenue)           as revenue
    from analytics.fact_order_items f
    join analytics.dim_date d on d.date_key = f.order_date_key
    where f.order_status not in ('cancelled', 'refunded')
    group by 1
)
select
    month_start,
    revenue,
    lag(revenue) over (order by month_start) as previous_month_revenue,
    round(
        100.0 * (revenue - lag(revenue) over (order by month_start))
        / nullif(lag(revenue) over (order by month_start), 0),
        1
    ) as pct_change
from monthly
order by month_start;


-- QUERY 2: Top 5 products by revenue within each category
-- Query 2 interpretation: Revenue is concentrated in a few products per category; the Smart Watch (4.52M) earns about 1.7 times the next best Electronics product.
with product_revenue as (
    select
        p.category_name,
        p.product_key,
        p.product_name,
        sum(f.line_revenue) as revenue
    from analytics.fact_order_items f
    join analytics.dim_product p on p.product_key = f.product_key
    where f.order_status not in ('cancelled', 'refunded')
    group by p.category_name, p.product_key, p.product_name
),
ranked as (
    select
        *,
        rank() over (partition by category_name order by revenue desc) as rank_in_category
    from product_revenue
)
select category_name, rank_in_category, product_name, revenue
from ranked
where rank_in_category <= 5
order by category_name, rank_in_category;


-- QUERY 3: Customer lifetime value and tier
-- Query 3 interpretation: Gold customers (top third) generate 55.8% of revenue and Bronze (bottom third) only 13.4%; a small number of customers have zero lifetime value.
with customer_ltv as (
    select
        c.customer_key,
        c.customer_id,
        c.first_name || ' ' || c.last_name   as customer_name,
        coalesce(sum(f.line_revenue), 0)     as lifetime_value,
        count(distinct f.order_id)           as orders
    from analytics.dim_customer c
    left join analytics.fact_order_items f
        on  f.customer_key = c.customer_key
        and f.order_status not in ('cancelled', 'refunded')
    group by c.customer_key, c.customer_id, c.first_name, c.last_name
),
bucketed as (
    select
        *,
        ntile(3) over (order by lifetime_value desc, customer_id) as bucket
    from customer_ltv
)
select
    customer_id,
    customer_name,
    orders,
    lifetime_value,
    case bucket when 1 then 'Gold' when 2 then 'Silver' else 'Bronze' end as tier
from bucketed
order by lifetime_value desc, customer_id;


-- QUERY 3b: Tier summary (supports the interpretation of query 3)
-- Query 3b interpretation: Tiers hold exactly 100 customers each, and the Gold floor (258,325) is roughly double the Silver floor (141,210), showing how skewed spending is.
with customer_ltv as (
    select
        c.customer_key,
        c.customer_id,
        coalesce(sum(f.line_revenue), 0) as lifetime_value
    from analytics.dim_customer c
    left join analytics.fact_order_items f
        on  f.customer_key = c.customer_key
        and f.order_status not in ('cancelled', 'refunded')
    group by c.customer_key, c.customer_id
),
bucketed as (
    select
        *,
        ntile(3) over (order by lifetime_value desc, customer_id) as bucket
    from customer_ltv
),
tiered as (
    select
        lifetime_value,
        case bucket when 1 then 'Gold' when 2 then 'Silver' else 'Bronze' end as tier
    from bucketed
)
select
    tier,
    count(*)                                                     as customers,
    round(sum(lifetime_value))                                   as tier_revenue,
    round(100.0 * sum(lifetime_value) / sum(sum(lifetime_value)) over (), 1) as pct_of_revenue,
    min(lifetime_value)                                          as min_ltv,
    max(lifetime_value)                                          as max_ltv
from tiered
group by tier
order by min(lifetime_value) desc;


-- QUERY 4: Payment success rate by payment method
-- Query 4 interpretation: Overall success rate is 81.6%; pay on delivery is highest (84.7%) and wallet lowest (79.5%), but with about 300 attempts per method the gap is within normal variation.
-- Pending payments have no final outcome yet, so they are excluded from the rate.
select
    coalesce(payment_method, 'ALL METHODS') as payment_method,
    count(*) filter (where payment_status = 'successful') as successful,
    count(*) filter (where payment_status = 'failed')     as failed,
    count(*) filter (where payment_status = 'refunded')   as refunded,
    count(*) filter (where payment_status = 'pending')    as pending_excluded,
    round(
        100.0 * count(*) filter (where payment_status = 'successful')
        / nullif(count(*) filter (where payment_status <> 'pending'), 0),
        1
    ) as success_rate_pct
from analytics.fact_payments
group by rollup (payment_method)
order by success_rate_pct desc;


-- QUERY 5: New versus returning customers each month
-- Query 5 interpretation: Returning customers outnumber new ones from May onward, and monthly new customers fell from 51 in February to 18 in October (the last full month), so growth increasingly depends on repeat buyers.

with customer_months as (
    select distinct
        f.customer_key,
        make_date(d.year, d.month, 1) as month_start
    from analytics.fact_order_items f
    join analytics.dim_date d on d.date_key = f.order_date_key
    where f.order_status not in ('cancelled', 'refunded')
),
first_month as (
    select customer_key, min(month_start) as first_month_start
    from customer_months
    group by customer_key
)
select
    cm.month_start,
    count(*) filter (where cm.month_start =  fm.first_month_start) as new_customers,
    count(*) filter (where cm.month_start >  fm.first_month_start) as returning_customers,
    count(*)                                                       as active_customers
from customer_months cm
join first_month fm on fm.customer_key = cm.customer_key
group by cm.month_start
order by cm.month_start;