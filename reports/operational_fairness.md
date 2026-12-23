# Who enters the review queue?

**Keep the amount rule as the reference. Fairness remains unresolved.**
In every development week, both policies reviewed a larger share of
payments from customers absent from the available history before that
week. A larger share of those customers also received at least one
review. Someone first observed this week may already have an account.

Restricting the comparison to unflagged payments changes the picture.
The group absent from prior history had the higher pooled review rate,
but the direction reversed in the last week. A pooled average alone
would hide this reversal. [Unflagged payments](../docs/label_provenance.md)
may include undetected fraud. Review admission does not establish a
delay, a decline or a confirmed error.

## Scope and interpretation

The [primary replay](../docs/xente_policy_validation.md) compares tree
and amount policies on the same Ugandan Xente payments during 2–22
January 2019. It assumes a seven-day label delay, ten daily payment
slots and a missed-flag cost ten times an unflagged review. The saved
queues stay fixed. Across all four breakdowns, missed-flag counts agreed
between policies within each group and week. Equal counts alone cannot
identify which payments were missed.

| Breakdown | Interpretation limit |
|---|---|
| Visible before week start | Membership can change between weeks. |
| Present in mature training history | Eligibility depends on the assumed delay. |
| Activity in the preceding 24 hours | One customer can contribute payments to both groups. |
| Repeated processing batch | Membership uses the full test period. Keep it out of decisions. [Matching records](data_integrity.md) remain separate payments. |

Count each customer once within each period and group. Repeat reviews
are admissions beyond the first within that group. Never add customer
counts across groups or weeks. A flagged customer-day counts as covered
if any payment for that customer entered review that day, even outside
the group. Only direct admissions of flagged payments count as hits.

## Evidence still needed

The three weeks share customers and some flags share batches. Weekly
variation describes sensitivity to timing. The summaries cannot support
customer-clustered subgroup intervals or establish protected-group
parity. Do not infer sensitive traits from payment history.

Before changing policy, compare channel, product, amount band and finer
history depth on an approved sample. Track score eligibility, repeat
suppression, exhausted slots, actual waiting time, overrides and final
outcomes separately. The saved group summaries capture admissions and
flags only, so they cannot isolate the cause of a difference. Keep all
group tables private pending disclosure review.

Run `python -m scripts.check_policy_results` then
`python -m scripts.review_fairness`. The latter checks payment totals
against the primary replay, reconciles weeks to pooled counts and pairs
each group across methods. Private outputs in `data/private/fairness`
include counts, rates per 1,000 of the named denominator and tree minus
amount differences. Customer-day coverage is a fraction. Undefined
rates remain missing.
