select
    category_id,
    trim(category_name) as category_name,
    description,
    created_at,
    updated_at
from {{ source('staging', 'categories') }}