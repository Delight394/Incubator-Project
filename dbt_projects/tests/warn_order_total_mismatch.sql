{{ config(severity='warn') }}

-- Known source problem (data_quality.md #12): order headers that disagree with their lines.
-- Handled by calculating revenue from order_items; reported here without failing the build.
with item_totals as (
    select order_id, sum(line_revenue) as items_total
    from {{ ref('stg_order_items') }}
    group by order_id
)
select o.order_id, o.total_amount, t.items_total,
       round(o.total_amount - t.items_total, 2) as diff
from {{ ref('stg_orders') }} o
inner join item_totals t on t.order_id = o.order_id
where abs(o.total_amount - t.items_total) > 1