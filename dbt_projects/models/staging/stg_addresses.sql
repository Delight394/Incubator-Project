-- postal_code is dropped: it is null in all 465 rows (see data_quality.md).
-- Text columns are only trimmed for now; stricter standardisation comes after
-- we have looked at the distinct values.
select
    address_id,
    customer_id,
    trim(address_type)  as address_type,
    trim(address_line)  as address_line,
    trim(city)          as city,
    trim(state)         as state,
    trim(country)       as country,
    is_default,
    created_at,
    updated_at
from {{ source('staging', 'addresses') }}