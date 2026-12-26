# Xente development experiments

The [version 1 policy protocol](xente_policy_validation.md) governed the
[completed arrival-time study](../reports/xente_policy_v1.md). It preserves
the earlier studies and separates rolling cutoff selection from daily ranking.

The [reserved evaluation](xente_protocol.md) is complete. The [model card](../model_cards/xente.md)
summarizes January only. Reserved results remain private. The research plan below records the earlier
development work. The later [Stage 1 closeout](../reports/stage1_closeout.md)
documents fictional monitoring and recovery separately from these results.
The [Stage 3 Copilot handoff](copilot_handoff.md) limits hosted testing
to fictional cases and cleared evidence. Historical payment records stay local.

21 December 2026 · Research review and experiment handoff

**Update.** Steps 1–4 below ran on January only. At ten daily slots the
amount rule tied logistic regression and LightGBM gained five hits.
At twenty slots the amount rule led LightGBM by one. See the
[comparison and uncertainty](../reports/xente_ranking.md). LightGBM is the evaluation candidate. No live threshold has been selected. The timing part of step 5 is complete. Account links remain untested.

**Original research question.** At ten
reviews per day, [logistic regression](../reports/xente_ranking.md) found
23 of 29 flags, with 187 false alerts. The one-hour count found zero.
Those results leave open whether a simple sort by absolute amount could
do as well. The [audit](../reports/xente_quality.md) shows a wide amount
range. It does not establish which features explain the result.

## Working review unit

One selected payment uses one slot. Reviewers assess that payment, even
when another payment from the same customer has already been selected
that UTC day. Count a hit only if the selected payment itself carries a
fraud flag. Compare direct hits at equal daily capacity and report false
alerts and distinct customer-days reviewed. Equal effort per payment is
an assumption. Actual investigation times are unknown.

Xente labels payments. There is no evidence that one review resolves
every payment for a customer. As a sensitivity check, keep only the
highest-ranked payment per customer per UTC day before filling slots.
Report coverage separately. Selecting an unflagged payment from someone
with a flagged payment that day adds coverage and zero direct hits.

This definition applies to development. Revisit it before final evaluation
if reviewers can investigate several linked payments as one case.

## What the evidence changes

| Evidence | Proposed use in this project |
|---|---|
| The [Fraud Detection Handbook](https://fraud-detection-handbook.github.io/fraud-detection-handbook/Chapter_4_PerformanceMetrics/TopKBased.html) evaluates investigations at a fixed capacity and describes grouping payments by card. | Keep transaction precision and recall. Separately report customer-day investigations. A selected customer may have a flagged payment later that day. Count that separately from directly selecting the flagged payment. Xente customer IDs are not card IDs. |
| [Thimonier et al.](https://arxiv.org/abs/2312.13896) found strong LightGBM results on real online card payments and sensitivity to distribution changes. | Test one small LightGBM model on identical inputs. Show each week, including the weakest one. Defer additional tree packages and anomaly detectors unless a specific failure justifies them. |
| [FraudTransformer (2025)](https://arxiv.org/abs/2509.23712) studied event order and time gaps using tens of millions of transactions and auxiliary events. | Try elapsed time since the previous payment before investing in a sequence model. Use an explicit missing-history indicator. Xente has only 42 affected customers across the full development history. |
| [BRIGHT](https://arxiv.org/abs/2205.13084) restricts information flow to historical payments. A [2025 payment-platform study](https://ieeexplore.ieee.org/document/11050645/) also uses registration events. | Audit whether account and subscription links actually connect different customers. Only try prior distinct-customer counts if the identifiers are available at scoring time and permitted. Xente lacks the registration stream used in the later study. |
| A [2026 preprint on synthetic tabular fraud data](https://arxiv.org/abs/2604.13125) examines whether simulated records preserve timing, bursts and shared-account patterns. | Keep genuine payments for evaluation. Use synthetic cases to test simultaneous events, missing histories and replay. Do not enlarge the evaluation sample with simulated fraud. |

These studies motivate tests. Their results do not predict performance in Uganda.

## January protocol and proposed follow-up

1. **Lock the comparison before fitting.** Reuse January 2–8, 9–15 and
   16–22 UTC. Train on labels assumed available strictly before each week
   under 1, 7 and 14 day delays. Use the existing time and hashed-key tie
   order. Preserve the gap and February reserve. January has already informed
   these proposals, so all comparisons here remain exploratory.
2. **Isolate the source of improvement.** Rank by absolute Amount alone,
   then compare the one-hour rule, existing logistic model, logistic model
   without amount magnitude, and LightGBM on the original six inputs.
   Keep the credit indicator in the reduced model. Exclude Value and raw
   identifiers. Start with 100 trees, learning rate 0.05, seven leaves,
   minimum 100 observations per leaf, seed 42, one CPU thread and no
   resampling. These are proposed starting settings, not tuned results.
3. **Measure what changes.** Use ten daily slots as an illustrative
   comparison and show five and twenty alongside it. At twenty the original
   logistic model already finds all observed flags, leaving no room to improve
   January recall. At five, one extra hit represents 1/29 of all flags.
   Count gains and losses on the same payments, distinct customers reached,
   false alerts, and reviews per hit. Include days with zero flags.
4. **Challenge apparent gains.** Repeat with one alert per customer per day.
   Show customers first observed that week separately from those seen earlier.
   Compare paired recall differences against logistic regression and the
   amount rule by resampling affected customers together with all their
   payments. Keep queues fixed. Report each week and the existing top-five
   exclusion diagnostic. A gain confined to one customer or delay is weak
   evidence. Prefer the simpler method on ties or inconsistent results.
5. **Only then test new inputs.** Add timing and link features separately.
   Appending future or simultaneous events must leave earlier features
   unchanged. Check cold starts and score changes after removing each group.
   Record failed experiments. Avoid repeated searches over these three weeks.

## Before a live pilot

End-of-day ranks require a full day of scores. For a live simulation, fix a
threshold using earlier data, process events in arrival order and log when
capacity runs out. Report unused slots, missed flags after exhaustion and
review delays. Obtain arrival, investigation and confirmation timestamps
and establish which unreviewed payments receive outcomes. Track daily input
and queue changes separately from performance on mature cohorts.

The reviewed evaluator ran once. Preserve the private report and use
fresh data for any new validation. Seven affected customers in the
evaluation week limit conclusions. Credit training stays on hold pending longer dated cohorts.
