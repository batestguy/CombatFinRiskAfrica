select systemloanid as loan_id, customerid as customer_id,
       cast(creationdate as timestamp) as created_at,
       cast(available_at as timestamp) as available_at
from {{ ref('raw_applications') }}
