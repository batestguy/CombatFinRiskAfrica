# Xente Uganda · Payment review model card

**Research only.** This card summarizes the previously released January
comparison. The separate February evaluation is complete and its results
remain private. No model or threshold has been approved for live use.

## What gets reviewed?

An analyst with ten review slots can inspect ten payments after a UTC day
closes. A second payment from one customer takes another slot. The budget
is illustrative. The full ranking cannot be known when a payment arrives,
so this experiment cannot justify an instant decline or estimate losses avoided.

The [Xente challenge](https://zindi.world/competitions/xente-fraud-detection-challenge)
provides Ugandan payment records. A hit means a selected payment carries
the provider's fraud flag. Confirmation dates and adjudication procedures
are unknown. Unflagged payments may still warrant investigation.

## How the rankings work

The [link audit](../reports/xente_links.md) examines shared use. Identifier meaning,
permitted operational use and arrival time remain unresolved. Both link
features stay excluded. Their incremental predictive value is unknown.
The feasibility audit counted prior shared identifiers. It did not fit
a graph model. No gain or zero gain can be inferred. A future comparison
requires permitted, time-stamped links and a fresh evaluation period
with the same velocity baseline and review budget.

The baseline puts the largest absolute amounts first. LightGBM uses log
payment magnitude in Ugandan shillings, sign, UTC hour and weekday, and
counts of strictly earlier customer payments within one hour and one day.
Simultaneous events do not count toward one another. Customer identifiers
group history only. Scores order payments and have no established
interpretation as calibrated fraud probabilities.

## Development evidence · 2–22 January 2019

| Daily slots | LightGBM hits out of 29 | Amount hits out of 29 |
|---:|---:|---:|
| 5 | 23 | 17 |
| 10 | 28 | 23 |
| 20 | 28 | 29 |

At ten slots the model used 210 reviews. Of those, 182 had no flag.
It found 96.6% of flags, and 13.3% of reviews yielded a flag. With an
assumed seven-day reporting delay, it gained six hits and lost one
relative to amount. The paired 95% interval for the recall difference
ran from −3.4 to +38.5 percentage points. Only 17 customers had flags.

The lead reversed at twenty slots. Limiting reviews to one per customer
per day also narrowed the ten-slot result to 20 versus 19 hits. Adding
elapsed time gave no consistent benefit. These development comparisons
informed the evaluation design and cannot establish future performance.

## Arrival-order threshold sensitivity

The [single-split study](../reports/xente_thresholds.md) and the
[rolling comparison](../reports/xente_policy_v1.md) address arrival-order
decisions. Reviewers cannot replace earlier admissions with later scores.
The development comparison provides no basis for approving a fixed
cutoff. In the [stability review](../reports/stability_review.md), learned
cutoffs fell while workload rose. Even an unchanged amount cutoff admitted
different volumes. Retain amount as the research reference. The demonstration
uses an independent points scale. Additional
aggregates and subgroup results remain private.

## Limits and next evidence

Before operational use, verify label timing, staff capacity and feature
availability. Test on fresh periods with a frozen policy. Measure repeat
customer burden, subgroup errors and the costs of misses and false alerts.
Account links and fairness remain unvalidated. Do not transfer these
findings to lending or other countries.

See the [data dictionary](../docs/data_dictionary.md), [January comparison](../reports/xente_ranking.md)
and [evaluation protocol](../docs/xente_protocol.md). The underlying
competition data are restricted. This summary grants no data rights.
