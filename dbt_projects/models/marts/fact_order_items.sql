{{
    config(
        materialized='incremental',
        unique_key='order_item_id',
        incremental_strategy='delete+insert'
    )
}}

-- Grain: one row per valid order line item.
-- Excluded: the 5 negative-quantity lines, and orders with no line items (no rows to join).
-- Revenue comes from line items, never from orders.total_amount.

with items as (
    select * from {{ ref('stg_order_items') }}
    where is_valid_quantity
),

orders as (
    select * from {{ ref('stg_orders') }}
),

customer_map as (
    select * from {{ ref('int_customer_map') }}
),

joined as (
    select
        i.order_item_id,
        i.order_id,
        i.product_id,
        o.customer_id,
        o.order_date,
        o.status as order_status,
        i.quantity,
        i.unit_price,
        i.discount_pct,
        i.line_revenue,
        -- an order status change must refresh its lines, so use the later of the two timestamps
        greatest(i.updated_at, o.updated_at) as source_updated_at
    from items i
    inner join orders o on o.order_id = i.order_id
)

select
    j.order_item_id,
    j.order_id,
    {{ surrogate_key('m.surviving_customer_id') }} as customer_key,
    {{ surrogate_key('j.product_id') }}            as product_key,
    cast(to_char(j.order_date at time zone 'UTC', 'YYYYMMDD') as int) as order_date_key,
    j.order_status,
    j.quantity,
    j.unit_price,
    j.discount_pct,
    j.line_revenue,
    j.source_updated_at
from joined j
left join customer_map m on m.customer_id = j.customer_id

{% if is_incremental() %}
where j.source_updated_at >= (
    select coalesce(max(source_updated_at), '1900-01-01'::timestamptz)
    from {{ this }}
    where source_updated_at <= current_timestamp    -- ignore future-dated rows
)
{% endif %}