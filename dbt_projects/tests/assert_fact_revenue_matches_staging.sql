-- Query to return a row if total fact revenue differs from total valid staging revenue.
with fact as (
    select sum(line_revenue) as total from {{ ref('fact_order_items') }}
),
stg as (
    select sum(line_revenue) as total from {{ ref('stg_order_items') }} where is_valid_quantity
)
select f.total as fact_total, s.total as staging_total
from fact f
cross join stg s
where abs(f.total - s.total) > 0.01