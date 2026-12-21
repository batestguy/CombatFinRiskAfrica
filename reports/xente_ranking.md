# Xente Uganda · January development results

## Capacity changes the ranking

Across 2–22 January 2019 the same 29 payment flags occurred on 21
customer-days across 17 customers. Each cell below counts flagged payments
selected for review. Totals held across assumed delays of 1, 7 and 14 days.

| Method | 5 daily | 10 daily | 20 daily |
|---|---:|---:|---:|
| Prior hour activity | 0 | 0 | 0 |
| Absolute payment amount | 17 | 23 | 29 |
| Logistic regression | 18 | 23 | 29 |
| Logistic regression without magnitude | 1 | 1 | 1 |
| LightGBM | 23 | 28 | 28 |

At ten slots LightGBM used 210 reviews, including 182 false alerts.
Precision was 13.3%, recall 96.6% and reviews per hit 7.5. The amount
rule required 9.1 reviews per hit. With a seven-day delay the tree found
4/4, 11/11 and 13/14 flags by week. It found 14/15 among returning
customers and 14/14 among those first seen that week. Removing the five
most concentrated customers after ranking left 14/14 hits.

Against amount, the seven-day tree gained six flags and lost one.
The paired 95% interval for the recall difference spans −3.4 to +38.5
percentage points. Against full logistic regression the corresponding
range is −3.1 to +39.3 points. Both include zero. Logistic regression
exchanged three hits for three misses against amount. Removing magnitude
cost 22 hits versus full logistic regression. This establishes sensitivity
to that input within this sample. It cannot identify the cause of fraud.

**One review per customer per day** changes the decision. At ten slots
and seven days of delay, LightGBM selected 20 flagged payments and amount
selected 19. On a different measure, amount covered all 21 flagged
customer-days while LightGBM covered 20. Coverage includes reviews of
unflagged payments on a flagged day. The primary development measure counts direct hits.
Without the cap, the 210 slots covered 131 distinct customer-days for
LightGBM and 140 for amount. Both reached 20 of 21 flagged customer-days.
The [review definition](../docs/fraud_methods.md#working-review-unit)
keeps the cap as a sensitivity check. The [final evaluation](../docs/xente_protocol.md) is complete and its results are private.

## Does time since the previous payment help?

Keep the original inputs for now. At ten daily reviews the extra inputs
produced no net gain under any assumed delay. Direct hits out of 29
for the seven-day assumption were as follows.

| Model | 5 reviews | 10 reviews | 20 reviews |
|---|---:|---:|---:|
| Logistic, original and timed | 18 | 23 | 29 |
| LightGBM, original and timed | 23 | 28 | 28 |

At ten reviews and seven days, both versions of each model selected the
same flagged payments. Weekly hits were 4, 8, 11 for logistic and 4, 11,
13 for LightGBM. Counts also matched within new and returning customers
and after excluding the five most concentrated customers. With one slot
per customer per day, both logistic versions found 19 and both tree
versions found 20.

Only the one-day delay at five slots improved direct hits for logistic,
from 18 to 19. The paired 95% interval for the recall change ran from
0 to +9.7 percentage points. At ten slots under that delay logistic
gained one flag and lost another. These exploratory comparisons cover
only 17 affected customers. Resampling customers holds fits and daily
queues fixed. Identical observed hits cannot establish future equivalence.

Run `python scripts/xente_ranking.py --timing` in the ranking environment.
The two additional inputs are log(1 + seconds since the strictly prior
customer payment) and a missing-history indicator. Missing gaps use zero
alongside the indicator. All other inputs, fits and queue rules match
the original comparison. No account links were added. Local outputs
are xente_timing_ranking.csv and xente_timing_intervals.csv. All 462
baseline rows and 192 original interval rows matched. The loader reads
the shared file and filters by timestamp before feature construction.
Reserved outcomes were excluded from fitting and evaluation. Results
assume immediate event visibility and retrospective daily ranking.

## Original logistic baseline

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
xente_intervals give all slices and paired differences versus the named reference.
NA denotes an undefined ratio. The audit environment runs the tests.

Refit each January 2, 9 and 16 at midnight UTC using events strictly
older than 1, 7 or 14 days. Use the six audited features with log1p
absolute amount and training-only standardization. Use default logistic
regression with 1,000 maximum iterations. Assume immediate event arrival.
Rank each completed UTC day by descending score or prior hour count,
then earliest time and hashed transaction key. Include zero-flag days.
February contributed no training or scoring records.

LightGBM 4.7.0 used 100 trees, seven leaves, learning rate 0.05,
minimum 100 observations per leaf, one thread, deterministic column-wise
training and seed 42. The reduced logistic model retains the sign.
Repeating the fits reproduced all common metrics and interval files.
Independent checks covered 462 summary rows and 192 paired comparisons.

## Local tools checked on 21 December 2026

ds-general loaded scikit-learn 1.9.0, LightGBM 4.7.0, XGBoost 3.3.0 and
CatBoost 1.2.7. drlca-rag loaded CPU PyTorch 2.14.1 without CUDA.
homl3 has Keras 2.14.0 and TensorFlow 2.14.1. TensorFlow listed no GPU
and emitted MessageFactory.GetPrototype errors. Verify compatibility
before use. Scikit-learn and LightGBM were used for modelling. No installs.
