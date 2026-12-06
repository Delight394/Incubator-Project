-- Grain: one row per payment attempt (an order can have several).
-- payment_date_key uses created_at because paid_at is null for failed and pending payments.

select
    p.payment_id,
    p.order_id,
    {{ surrogate_key('m.surviving_customer_id') }} as customer_key,
    cast(to_char(p.created_at at time zone 'UTC', 'YYYYMMDD') as int) as payment_date_key,
    p.payment_method,
    p.payment_status,
    p.amount,
    p.transaction_ref,
    p.paid_at
from {{ ref('stg_payments') }} p
inner join {{ ref('stg_orders') }} o on o.order_id = p.order_id
left join {{ ref('int_customer_map') }} m on m.customer_id = o.customer_id