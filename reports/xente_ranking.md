# Xente Uganda · January development results

From 2–22 January 2019, 19,718 payments included 29 flags across 17
customers. Under all three assumed delays the one-hour activity rule found
zero flags at each capacity. Logistic regression produced the totals below.

| Daily slots | Reviews | Flags found | False alerts | Precision | Recall | Affected customers reached |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 105 | 18 | 87 | 17.1% | 62.1% | 13 |
| 10 | 210 | 23 | 187 | 11.0% | 79.3% | 15–16 |
| 20 | 420 | 29 | 391 | 6.9% | 100% | 17 |

At ten slots and seven days of delay, weekly hits were 4/4, 8/11 and
11/14. Customers seen before the scoring week accounted for 12/15 hits
among their flags. Those first observed that week accounted for 11/14.
Status stays fixed for the week. Outside the five customers with the most
flags, 12/14 were found. This retrospective check leaves ranks unchanged.
Allowing one review per customer per day reduced hits to 19/29 at both
10 and 20 slots. Only the reviewed payment gets credit.

The seven-day, ten-slot recall interval spans 60.0–96.2% using 5,000
paired percentile bootstrap draws of 17 affected customers with replacement
(seed 42, fixed fits and queues). This measures sensitivity to customer mix.
Perfect or zero observed recall yields a degenerate interval. Neither
extreme establishes future performance. Actual confirmation delays are
unknown. No live routing, prevented loss or deployment claim follows.

## Reproduction

Run `python scripts/xente_ranking.py` in ds-general (Python 3.12.13,
`requirements-ranking.txt`) with the private Xente archive identified in
split_feasibility.md. The private aggregate CSVs xente_ranking and
xente_intervals give all slices and recall differences versus activity.
NA denotes an undefined ratio. The audit environment runs the tests.

Refit each January 2, 9 and 16 at midnight UTC using events strictly
older than 1, 7 or 14 days. Use the six audited features with log1p
absolute amount and training-only standardization. Use default logistic
regression with 1,000 maximum iterations. Assume immediate event arrival.
Rank each completed UTC day by descending score or prior hour count,
then earliest time and hashed transaction key. Include zero-flag days.
February contributed no training or scoring records.

## Local tools checked on 21 December 2026

ds-general loaded scikit-learn 1.9.0, LightGBM 4.7.0, XGBoost 3.3.0 and
CatBoost 1.2.7. drlca-rag loaded CPU PyTorch 2.14.1 without CUDA.
homl3 has Keras 2.14.0 and TensorFlow 2.14.1. TensorFlow listed no GPU
and emitted MessageFactory.GetPrototype errors. Verify compatibility
before use. Only scikit-learn was exercised in modelling. No installs.
