# What can we monitor over time?

**Phase 3, stage 1 · 23 December 2026.** We can describe weekly changes
in payment volume and recorded flags in the Ugandan Xente development
sample. We cannot establish that a fixed model became less accurate.
No fresh, untouched evaluation period with verified outcome times has
been identified.

## What changed in January?

Each row covers seven UTC days. The rate divides provider flags by
payments in that week, including repeat payments by the same customer.

| January 2019 | Payments | Provider flags | Flags per 1,000 payments |
| --- | ---: | ---: | ---: |
| 2–8 | 6,048 | 4 | 0.66 |
| 9–15 | 6,471 | 11 | 1.70 |
| 16–22 | 7,199 | 14 | 1.94 |

Source: [Published split counts](split_feasibility.md), seven-day delay
rows. Each week appears once. The delay scenarios reuse the same payments.
The [model card](../model_cards/xente.md) reports only 17 customers with
flags across these weeks. Four flags in the first week give a fragile
reference rate. These descriptive differences cannot set an alert threshold.

## Monitoring decisions

| Question | Decision and evidence needed |
| --- | --- |
| Did payment inputs change? | Volume is observable. Comparing the six feature distributions requires permitted, consistently computed reference and later batches. Check keys, missing values, event availability and schema first. |
| Did model scores change? | The [weekly review](stability_review.md) shows movement in high scores. Weekly refitting and selection changes prevent isolating input drift. Hold the model, preprocessing and review policy fixed for a new comparison. |
| Did detection quality change? | Defer. [Outcome timestamps](../docs/label_provenance.md) are missing. Require dated confirmations and clearance rules, a fresh cohort and a fixed observation window. Report pending outcomes separately. |
| Can credit performance be monitored? | Keep training on hold. The [credit timeline](split_feasibility.md) lacks enough mature periods. Keep lending and payment results separate. |

For a future approved comparison, freeze two non-overlapping UTC windows
and version the model before scoring. Compare the model with absolute
amount at the same daily review budget. Report flags found per reviewed
payment and per eligible flag, with counts, customer concentration and
uncertainty. Leave a rate undefined when its denominator is zero.

The [February evaluation](../docs/xente_protocol.md) is complete and
private. Do not reopen it for monitoring or threshold selection. This
assessment used existing documentation only. New row-level reports and
exports require a separate permissions review.

**26 December follow-up.** The [fictional rehearsal](synthetic_monitoring.md)
tested a known input change and pending outcomes. The [closeout](stage1_closeout.md)
records local version recovery. Historical model registration, live alerts
and deployment remain outside the approved demonstration.
