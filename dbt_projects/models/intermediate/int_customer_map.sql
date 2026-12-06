-- Maps every source customer_id to the customer that survives deduplication.
-- Rule: customers sharing an email are the same person; the earliest signup survives.
-- Customers without an email cannot be matched, so each one survives as itself.

with customers as (
    select * from {{ ref('stg_customers') }}
),

with_email as (
    select
        customer_id,
        first_value(customer_id) over (
            partition by email
            order by signup_date, customer_id
        ) as surviving_customer_id
    from customers
    where email is not null
),

without_email as (
    select
        customer_id,
        customer_id as surviving_customer_id
    from customers
    where email is null
)

select * from with_email
union all
select * from without_email