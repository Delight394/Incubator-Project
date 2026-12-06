select
    order_id,
    customer_id,
    shipping_address_id,
    order_date,
    -- 'completed', 'Completed' and 'COMPLETE' all become 'completed'
    case
        when lower(trim(status)) in ('complete', 'completed') then 'completed'
        else lower(trim(status))
    end as status,
    total_amount,       -- unreliable: revenue is calculated from order_items instead
    created_at,
    updated_at
from {{ source('staging', 'orders') }}