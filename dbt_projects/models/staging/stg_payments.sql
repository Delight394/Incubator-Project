select
    payment_id,
    order_id,
    lower(trim(payment_method)) as payment_method,
    lower(trim(payment_status)) as payment_status,
    amount,
    transaction_ref,    -- null for pending payments: expected
    paid_at,            -- null for failed and pending payments: expected
    created_at,
    updated_at
from {{ source('staging', 'payments') }}