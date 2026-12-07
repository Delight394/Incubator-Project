-- Query to return rows if any non-positive quantity reached the fact table.
select order_item_id, quantity
from {{ ref('fact_order_items') }}
where quantity <= 0