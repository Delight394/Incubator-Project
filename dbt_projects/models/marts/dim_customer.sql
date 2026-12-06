with map as (
    select * from {{ ref('int_customer_map') }}
),

survivors as (
    select c.*
    from {{ ref('stg_customers') }} c
    inner join map m on m.customer_id = c.customer_id
    where m.customer_id = m.surviving_customer_id     -- duplicates (301-310) drop out here
),

ranked_addresses as (
    select
        *,
        row_number() over (
            partition by customer_id
            order by (address_type = 'shipping') desc,
                     coalesce(is_default, false) desc,
                     address_id
        ) as rn
    from {{ ref('stg_addresses') }}
),

best_address as (
    select * from ranked_addresses where rn = 1
)

select
    {{ surrogate_key('s.customer_id') }} as customer_key,
    s.customer_id,
    s.first_name,
    s.last_name,
    s.email,
    s.phone,
    s.signup_date,
    s.is_active,
    a.city,
    a.state,
    a.country,
    coalesce(r.region, 'Unknown') as region
from survivors s
left join best_address a on a.customer_id = s.customer_id
left join {{ ref('state_regions') }} r on r.state = a.state