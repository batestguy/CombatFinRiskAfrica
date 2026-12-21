# Xente reserved evaluation protocol

## Decision and scope

Use ten payment reviews per completed UTC day. This was the illustrative
development budget. It is an experimental assumption because staffing
and investigation time are unknown. Each payment costs one slot, including
repeat customers. Compare LightGBM with descending absolute payment amount.
At this budget the development comparison favored LightGBM by five flags,
with substantial uncertainty. Timing added no consistent benefit. These
choices were informed by development results. No live policy is approved.

## Locked procedure

1. Verify the Xente archive against [the feasibility audit](../reports/split_feasibility.md)
   and use its labelled training file with the existing schema and key
   checks. Evaluate the half-open interval from 2019-02-06 00:00 UTC to
   2019-02-13 00:00 UTC. Check only the payment count before scoring. Prior feasibility work saw aggregate counts
   (8,697 payments, 25 flags, seven affected customers). Check flag and customer
   counts only after all queues are frozen. Stop on any mismatch.
   Separate evaluation labels at ingestion. Exclude them from all
   scoring inputs, validation and diagnostics until selection is locked.
2. Fit once at the start of that interval per assumed label delay. Use
   seven days as the primary development reference and one and fourteen
   days as sensitivity checks. Actual confirmation times are unknown.
   Use all events strictly before start minus delay for training, including
   eligible gap events. Never train on evaluation outcomes.
3. Use Python 3.12 and requirements-ranking.txt. Reuse feature and ranking logic from scripts/xente_quality.py
   and scripts/xente_ranking.py. Their entry points are development-only.
   Before accessing the reserve, implement a separate evaluator and
   verify label isolation, time boundaries, ties and capacity on synthetic
   fixtures. Require independent review of that implementation. Use log1p absolute Amount, negative sign
   indicator, UTC hour and weekday, and same-customer counts over the
   preceding hour and day, left inclusive and right exclusive. Assume
   immediate observation. Include earlier gap and evaluation events in
   history without labels. Exclude simultaneous peers, identifiers as
   predictors, elapsed time and account links.
4. Use LGBMClassifier with 100 trees, learning rate 0.05, seven leaves,
   minimum 100 rows per leaf, seed 42, deterministic column-wise mode,
   one thread and remaining pinned defaults. Rank by descending positive
   probability or absolute Amount, then earlier event time and ascending
   pandas hash of TransactionId as in select. Preserve source order for
   exact ties. Select up to ten per day with no carryover or score floor.
   Freeze selections before joining evaluation labels. Repeat at five and
   twenty slots only as sensitivity checks. Include zero-flag days.
   Run all nine delay and capacity combinations for both methods.

## Reporting

Primary result is the pooled difference in flagged-payment recall
(LightGBM minus amount) at ten slots and seven days. Report both methods'
hits, missed flags, gains and losses, precision, false alerts, reviews,
distinct affected customers reached and daily totals. Use NA for undefined
ratios. Split by customer observed before the week versus first seen during
it, keeping queues fixed. Show concentration and the effect of omitting
each affected customer in turn from recall calculations without reranking.

Use the existing paired customer bootstrap with 5,000 draws, seed 42
and 2.5th and 97.5th percentiles. The interval conditions on fixed fits
and queues. Seven affected customers and one week support descriptive
interpretation only. Report all scenarios, including reversals and ties.
Do not tune, replace the candidate, infer prevented losses or declare a
deployment winner from this sample. Log deviations and preserve the
original result. Changes after scoring require fresh evaluation data.
