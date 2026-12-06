select
    order_item_id,
    order_id,
    product_id,
    quantity,
    unit_price,
    discount_pct,
    round(quantity * unit_price * (1 - coalesce(discount_pct, 0) / 100.0), 2) as line_revenue,
    (quantity > 0) as is_valid_quantity,   -- 5 lines have quantity = -1; excluded in the fact table
    created_at,
    updated_at
from {{ source('staging', 'order_items') }}