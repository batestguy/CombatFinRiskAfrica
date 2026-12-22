# Arrival-time evaluation · January development replay

The [frozen design](../docs/xente_policy_validation.md) compares review
policies on the same stream. Unlike a [completed-day ranking](xente_ranking.md),
a policy cannot recover a slot used before a later payment arrives.

Three weekly tests use separately fitted earlier selection weeks. For each
method, cutoff candidates come from those earlier scores alone. The daily
limit is a ceiling. Every test action is fixed before its outcome is joined.
Six methods, three lags, three daily limits, four relative costs and two
review units give 1,296 weekly policy rows. These are overlapping scenarios.

**Decision.** Retain amount as the reference. No operational cutoff or
deployment follows from development data. See the [paired review](baseline_review.md).
The [label register](../docs/label_provenance.md) explains the limits of
the outcome and the [integrity audit](data_integrity.md) covers repeated events.

## Reproduction

Use Python 3.12.13 and requirements-ranking.txt. Start with
`python -m scripts.check_policy_design` and `python -m scripts.check_policy_synthetic`.
The second check exercises both complete and unsupported schedules using
fictional payments and stand-in scores.

The completed development run used `python -m scripts.xente_policy --development`
in an authorized workspace. It refuses to replace the original output.
An in-memory repeat matched all 16 aggregate tables. For existing results,
run `python -m scripts.check_policy_results`, then `python -m scripts.review_baselines`.
The latter also requires matplotlib 3.11.1. Use `python -m scripts.plot_policy`
for cost, cutoff and precision–recall panels. Keep all outputs local.

The published protocol omits the pilot cutoff and a training count. Its design and
decision criteria match the original. The verifier checks the release
text and, where retained locally, the original frozen text. The run
manifest identifies the original protocol and source fingerprints.
No February evaluation was repeated. New tables, charts and fine-grained
comparisons remain outside the public repository.
