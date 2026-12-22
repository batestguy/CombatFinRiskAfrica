# Xente · Forward validation of review decisions

Version 1 · 22 December 2026 · Phase 2 correction 3 · Development only

**Question.** At ten payment reviews per UTC day, does a weekly refitted
LightGBM policy have lower illustrative review cost than an amount rule
when each chooses its cutoff using the same earlier weeks? Compare on
identical arrivals. A negative difference favours the tree. The risk
measure is cost against provider flags per 1,000 payments.

**Scope.** This is a prospective specification for a retrospective
experiment. January already informed model choice and the earlier
[one-split study](../reports/xente_thresholds.md). Its selected cutoff is
historical context only. No tuning against February, no repeat of the
[reserved ranking run](xente_protocol.md), no live approval. A subsequent
independent test would require new data and a separate decision.

## 1 · Data and timing

Use the fingerprinted Xente training archive and the development checks
in [the integrity audit](../reports/data_integrity.md). Filter before
analysis to starts strictly before 23 January 2019 UTC. Keep 68,602
unique payments including repeated batches. Validate 16 fields, keys,
nonmissing values, finite amounts, UGX and country code 256. Stop on drift.
No private reserved report or unlabelled competition test is an input.
Use the [label register](label_provenance.md). FraudResult = 1 is a flag.
Zero means unflagged. Do not infer independent clearance.

The labelled source contains future rows. Separate labels at ingestion.
For a fit at S and lag L days, expose labels only when start + L < S.
Assume events themselves are visible immediately. Count strictly earlier
same-customer payments over [start − window, start), including the label
gap. Ties never see one another. Equal starts use ascending pandas hash
of TransactionId for queue order, then ascending TransactionId for hash
ties. Keep raw IDs out of the predictors, outputs and logs.

## 2 · Calendar and separation

All blocks run Wednesday 00:00 UTC to the following Wednesday, end
excluded. Each row below is a separate outer test. Each P block is scored
by a model trained at its own start with the same maturity lag.

    Primary lag       DECEMBER 2018              JANUARY 2019
    Week starting      05    12    19    26    02    09    16
    Test A              ·     P     P     G     T     –     –
    Test B              ·     ·     P     P     G     T     –
    Test C              ·     ·     ·     P     P     G     T

    P  Choose a cutoff from earlier out-of-sample scores.
    G  Observe activity while labels mature. Do not tune on this week.
    T  Replay arrivals using the cutoff fixed before the week starts.
    ·  Earlier history, subject to maturity.    –  Future, excluded.

| Outer start | Selection weeks at 1 or 7 days | Selection weeks at 14 days | Test payments |
|---|---|---|---:|
| 2 Jan | 12 Dec and 19 Dec | 5 Dec and 12 Dec | 6,048 |
| 9 Jan | 19 Dec and 26 Dec | 12 Dec and 19 Dec | 6,471 |
| 16 Jan | 26 Dec and 2 Jan | 19 Dec and 26 Dec | 7,199 |

Choose the two latest full aligned weeks ending at or before outer start
minus lag. The one-day scenario therefore has six days of extra margin.
An earlier test can subsequently supply mature labels under this rule.
The outer model expands its training history through the eligible cutoff.
Carry the selected numeric cutoff across that refit. Report score drift.
No outer-week distribution, target or later decisions may set that cutoff.
Cache predictions only by matching source, model, lag and start. Never use
the outer fit to recreate selection-week predictions.

For every selection and test fit, log start, lag, exclusive maturity
boundary, eligible and excluded immature rows, eligible customers,
positive and negative counts, affected customers and event dates.
Report scored rows, customers, overlapping training customers and
missing days. Add scored outcome counts only after freezing decisions.
Use one row per unique fit start, method and lag. For each outer fold
also record combined selection rows and class counts before applying
the support rule. Reconcile against the [calendar audit](../reports/methods_audit.md).

## 3 · Methods and choice rule

Use Python 3.12.13 and requirements-ranking.txt, seed 42. Match
[scripts/xente_ranking.py](../scripts/xente_ranking.py). Fix predictors:
log1p absolute signed Amount, negative sign, UTC hour and weekday, and
one-hour and 24-hour counts. Exclude Value, batch, network links, elapsed
time, demographics and labels. No imputation, oversampling, feature search,
calibration fitting or parameter search. The point-based demo stays separate.

| Policy | Score or action |
|---|---|
| None | Admit nothing |
| First arrivals | Admit in order until full |
| Amount · primary comparator | Absolute Amount in UGX, retaining fractions |
| Activity | One-hour count |
| Logistic | Training-only StandardScaler then LogisticRegression with 1,000 iterations maximum, positive-class probability |
| Tree · primary candidate | Positive-class score, 100 trees, seven leaves, rate 0.05, minimum 100 observations per leaf, deterministic column-wise training, one thread, seed 42, remaining pinned defaults |

For logistic regression use predict_proba for class 1 instead of the
ranking script's decision_function. This deliberate change leaves the
fitted pipeline intact and supports the probability diagnostics.

These four numerical policies use **the same candidate construction**.
Pool their own two P weeks separately for each model and lag. Sort that
policy's scores descending. For each target of 1, 2, 3, 5, 7, 10, 15, 20
and 30 payments per day, use the score at one-based rank 14 times the
target across both weeks. Add explicit admit-all and admit-none sentinels.
Deduplicate identical numeric cutoffs. These anchors place candidates
near the capacity range while respecting different score scales. They do
not guarantee that volume, especially for tied activity counts. Report
candidate counts, ties and realized volumes. Never derive anchors from T.
If fewer than 420 selection payments are available, stop for a cohort
check. Use full precision for selection and threshold comparisons.

For each capacity, cost ratio and review unit, simulate every candidate
over both P weeks, resetting slots daily. Minimise total unflagged reviews
plus ratio times missed flags. Break exact ties by fewer reviews, then
higher cutoff, ordering none above all finite values and all below them.
Save every candidate loss and chosen cutoff before scoring T. The two
constant policies never tune. Evaluate every method without choosing a
winner on T. Pooling P outcomes is allowed only for tuning. Their minimum
cost is not a performance estimate.

**Fictional queue check.** One slot remains. An unflagged payment scoring
0.20 arrives before a flagged payment scoring 0.60. At 0.10 the first
uses the slot and the second is missed, costing 11 units at the primary
ratio. At 0.25 the second receives the slot and the cost is zero. Both
queues use one slot. This example checks displacement and makes no
recommendation about either score.

## 4 · Operational replay

Primary assumptions are seven days, ten daily slots, ten cost units per
missed flag and one per unflagged review, one slot per payment. These
are research conventions inherited from the earlier comparison. Cross
1/7/14 days, 5/10/20 slots, 1/10/50/100 cost ratios and two review units
for 72 scenarios. None is a monetary estimate or a measure of avoided
loss. Correct decisions carry zero incremental cost in this illustration.

Admit if score ≥ cutoff and a slot remains. In the secondary unit, allow
only one admitted payment per customer per UTC day. A rejected payment
does not use the customer's allowance. For attribution, first mark
below-cutoff events, then repeat-customer suppression, then full capacity,
then admissions. Never reserve future slots, backfill, carry over or
change an earlier action. Record the time of the last admission when a
day fills, even without overflow. Reset at midnight. No decline, staffing
delay, actual analyst service or mandatory-rule override is simulated.

## 5 · Measurement and diagnostics

Freeze per-method actions before joining the relevant test labels. Keep
payment keys internal for paired comparisons. Reconcile one row per key.
Use V for unflagged reviews and M for missed flagged payments. Primary
contrast = 1,000 × [(V_tree − V_amount) + 10 × (M_tree − M_amount)] /
19,718. For a week or sensitivity use its own denominator and ratio.
Count every payment, including zero-flag days. Report:

- All three weeks, pooled totals and equal-week averages of defined
  weekly rates with the number defined. Show both total and per-1,000
  cost. Include prevalence, reviewed, V, hits, M, precision (hits/reviews),
  recall (hits/flags), reviews per hit, distinct flagged customers reached
  by direct hits, and customer-day coverage. Divide distinct customer–UTC
  date pairs with both a flag and any review by all pairs with a flag.
  Show NA for a zero denominator. Never substitute zero or drop a week.
- Pair each method with amount. Count reviewed by both, only each, neither,
  flags gained and lost, displacement after the cap, daily unused slots,
  full days, overflow and suppressed flags by cause. Compare at the same
  maximum capacity and report different usage. Completed-day top-k figures
  belong in a separate retrospective panel.
- Record selection grids and the next-best distinct decision set's cost
  gap. Show a cutoff and score-distribution plot by week and method, a
  paired loss plot around zero, and daily admissions versus capacity with
  overflow annotations. For numerical methods compute weekly average
  precision (step-weighted precision by recall increment) with prevalence,
  precision–recall curves and ROC area when both classes exist. Scores
  across refits need not be comparable. Do not pool scores for these curves.
- For logistic and tree only, report weekly Brier mean squared error and
  descriptive reliability with ten fixed equal-width bins on [0,1],
  left-closed, final bin inclusive. ECE is the sum of absolute bin gaps
  weighted by bin count over all observations. Display counts, positives,
  mean scores and observed fractions. Empty bins have zero weight. Sparse
  bins, unknown delays and selective verification preclude probability
  claims. A learned calibrator needs separate forward calibration data.
- At primary settings break out pre-week visibility, presence in mature
  training, zero versus nonzero prior-day activity and repeated versus
  singleton batches in the test period. Report distinct flagged batches
  with any direct hit and repeat reviews per customer. Hold queues fixed.
  Batch membership is retrospective and never a decision feature. Do not
  merge matching records. Carry the [record sensitivity](../reports/data_integrity.md)
  alongside results. Suppress identifying slices in publication.

## 6 · Uncertainty and decision limits

For the primary contrast on fixed pooled actions, aggregate the paired
cost difference and payment count by customer across all three weeks.
Sort by customer ID, sample as many customers as observed with replacement
5,000 times using NumPy default_rng(42), keeping each customer's entire
history together. In each draw divide summed paired differences by summed
payments and multiply by 1,000. Report 2.5th and 97.5th percentiles
(linear interpolation). For paired recall difference repeat using
affected customers, summed hit differences and summed flags. Show any
degeneracy. These ranges describe sensitivity to customer mix conditional
on the fitted policies and queues. They cannot measure independent time
variation, refitting uncertainty or future congestion.

Show all three weekly signs. Define affected as having at least one flag
across the three test weeks. Separately omit each affected customer once,
then evaluate every valid top-five exclusion tied by pooled flag count.
For each exclusion remove all its customers' payments from the original
pooled test rows without rerouting. Recompute primary paired cost per
1,000 retained payments and recall difference on retained flags. Report
ranges and retained counts. Only pooled paired cost determines the exclusion
sign check. Every exclusion must preserve the strict direction. Zero or
undefined cost fails it. Never use these diagnostics to choose live alerts.

Stop on wrong fingerprint, dates, schema, key mismatch, leakage, missing
days, nonfinite values, invalid capacities, failed convergence or inconsistent
totals. Do not repair by selecting another lag. A training or combined P
sample missing either class is unsupported for model comparison. Never
skip or replace a scheduled block. Flag tiny counts explicitly, including
the earliest 14-day fit. If a required primary
block is unsupported or has no test flags, report an inconclusive comparison.

Use “consistent exploratory cost advantage” only when the pooled primary
difference and all three weekly differences are strictly negative, the
conditional cost interval lies below zero, and customer exclusions retain
the direction. Apply the symmetric rule for amount. Otherwise report no
consistent advantage. Mark sign reversals across assumptions as scenario
dependence and limit any statement to its named setting. This conservative
description is not a significance test. No decision on deployment, an
optimal cutoff or a universal winner is permitted from these data.

## 7 · Execution gates

Before fitting, independently review the implementation on fictional
fixtures. Verify training maturity at equality, tied starts, later-event
invariance, held-label mutation, midnight reset, exhaustion without
overflow, earlier displacement, customer suppression, cutoff ties,
one-class handling, paired arithmetic and deterministic repetition.
Reconcile 3 tests × 72 scenarios × 6 methods = 1,296 weekly policy rows
before diagnostics if all supported. Preserve unsupported rows with reasons.
Record source and protocol fingerprints, code revision and local changes,
environment, dates, seeds, attempts and failures. Save only local aggregates
and charts. Never overwrite the original January or reserved outputs.

Any later design change requires a dated amendment, rationale and separate
results. Even a clean run is exploratory. Obtain independently observed
mature outcomes, justified costs and staffing, and a fresh untouched time
period before considering a live policy. The [methods audit](../reports/methods_audit.md)
contains the supporting research and the remaining fairness and operational gates.

Run `python -m scripts.check_policy_design` to check the version 1 text,
calendar and design counts offline. This check does not evaluate models.
