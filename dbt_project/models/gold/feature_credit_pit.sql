-- Conditional on observation at creation when no ingestion timestamp exists.
select a.loan_id, a.created_at as application_at,
       count(h.loan_id) as prior_applications,
       max(h.created_at) as latest_prior_at
from {{ ref('applications') }} a
left join {{ ref('history') }} h
  on a.customer_id = h.customer_id
 and h.loan_id <> a.loan_id
 and h.created_at < a.created_at
 and h.available_at < a.created_at
group by a.loan_id, a.created_at
