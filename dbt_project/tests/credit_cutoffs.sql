select coalesce(a.loan_id, g.loan_id) as loan_id
from {{ ref('applications') }} a
full outer join {{ ref('feature_credit_pit') }} g on a.loan_id = g.loan_id
where a.loan_id is null or g.loan_id is null
   or g.application_at is distinct from a.created_at
   or g.latest_prior_at >= g.application_at
   or g.prior_applications is null
   or (g.prior_applications = 0) <> (g.latest_prior_at is null)
