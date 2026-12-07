{{ config(severity='warn') }}

-- Known source problem (data_quality.md #7): negative quantities.
-- Handled by the fact table exclusion; reported here without failing the build.
select order_item_id, order_id, quantity
from {{ ref('stg_order_items') }}
where not is_valid_quantity