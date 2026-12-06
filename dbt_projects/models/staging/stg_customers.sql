select
    customer_id,
    initcap(trim(first_name))        as first_name,
    initcap(trim(last_name))         as last_name,
    lower(nullif(trim(email), ''))   as email,
    nullif(trim(phone), '')          as phone,
    signup_date,
    is_active,
    created_at,
    updated_at
from {{ source('staging', 'customers') }}