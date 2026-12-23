# Phase 2 · Can one cutoff carry across weeks?

**Keep amount as the reference. No fixed cutoff is supported.** In the
primary replay, both learned cutoffs fell each week while review volume
rose. The upper tail of each score distribution moved sharply after the
first week. The amount cutoff held steady in the last two weeks, yet
different numbers of payments were admitted. A stable number alone
cannot guarantee a stable workload.

## What the scores tell us

For the three weeks beginning 2, 9 and 16 January 2019, compare the sum
of predicted probabilities with the count of provider flags. Under the
seven-day delay assumption, logistic regression overpredicted the total
each week. The tree came closer in aggregate, with errors in both
directions. Aggregate agreement can hide errors within score bands.
Most payments fell in the lowest tenth of the score scale. The other
bands had few observations or were empty, so even small average errors
give little assurance about the payments most likely to reach review.

The [label register](../docs/label_provenance.md) documents unknown
verification and reporting delays. These scores cannot establish the
probability of confirmed fraud. The saved bin means cannot recover an
individual-level calibration slope. Any future calibration fit needs
separate forward predictions and a later untouched evaluation.

## What tied choices mean

Multiple payments can equal a cutoff. All qualify before customer and
capacity rules apply. A separate issue arises when different cutoffs
minimise selection cost. Some learned policies tied even though they
admitted different payments in the selection weeks. The primary settings
had unique minima. The [frozen rule](../docs/xente_policy_validation.md)
resolves equal costs by fewer reviews and then the higher cutoff.
Changing the fit, selection pool and incoming payments together prevents
attribution of workload changes to any one factor.

Run `python -m scripts.check_policy_design`, then
`python -m scripts.check_policy_results` and `python -m scripts.review_stability`
in the ranking environment. The last command writes private weekly
diagnostics under `data/private/stability`. Compare consecutive weeks
within each method, delay, capacity, review unit and cost ratio. Include
the no-review choice as a distinct state. Repeated settings share
payments and provide no independent replications. The original
cutoff plot remains local in
`data/private/policy_v1/cutoffs.png`.
