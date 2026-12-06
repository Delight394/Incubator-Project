select
    {{ surrogate_key('p.product_id') }} as product_key,
    p.product_id,
    p.sku,
    p.product_name,
    p.category_id,
    c.category_name,
    p.unit_price,
    p.cost_price,
    p.is_active
from {{ ref('stg_products') }} p
left join {{ ref('stg_categories') }} c on c.category_id = p.category_id