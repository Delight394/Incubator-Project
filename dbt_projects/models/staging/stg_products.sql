select
    product_id,
    category_id,
    trim(sku)           as sku,
    trim(product_name)  as product_name,
    unit_price,
    cost_price,         -- 5 products have a null cost_price; kept as null (see data_quality.md)
    is_active,
    created_at,
    updated_at
from {{ source('staging', 'products') }}