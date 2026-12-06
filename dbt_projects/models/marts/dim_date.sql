-- One row per calendar day, 2025-01-01 to 2027-12-31 (1,095 rows).

with days as (
    select generate_series(
        '2025-01-01'::date, '2027-12-31'::date, interval '1 day'
    )::date as full_date
)

select
    cast(to_char(full_date, 'YYYYMMDD') as int)   as date_key,
    full_date,
    cast(extract(year from full_date) as int)     as year,
    cast(extract(quarter from full_date) as int)  as quarter,
    cast(extract(month from full_date) as int)    as month,
    trim(to_char(full_date, 'Month'))             as month_name,
    cast(extract(day from full_date) as int)      as day,
    trim(to_char(full_date, 'Day'))               as day_of_week,
    extract(isodow from full_date) in (6, 7)      as is_weekend
from days