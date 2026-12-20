# Can we test predictions on later records?

**Credit — hold model training.** The application span is shorter than two
successive 15-day terms. Even under immediate reporting at the estimated
due date, three sequential periods for fitting, calibration and evaluation
cannot mature in time. Keep the feature audit. Obtain longer dated cohorts
with actual outcome timestamps before testing a repayment model.

**Fraud — proceed with exploratory backtesting only.** The calendar allows
three development weeks and a reserved final week. A reported label has no
confirmation timestamp here. The gaps below are assumptions, so these splits
cannot establish operational performance.

## How to read the tables

Each cutoff starts a seven-day window. Training uses all earlier events
whose assumed outcome time is strictly before the cutoff. Excluded counts
earlier events still waiting for outcomes. Next counts all labelled events
in the following week, including its start and excluding its end. People
are distinct customer IDs. Shared counts customers present in both eligible
training and the next window. Plus means late or fraud. Minus means on-time
or unflagged. Only labelled files are used. No model was fitted.

## SuperLender · repeat loans

Applications run from 2017-07-01 00:35:20 to 2017-07-30 21:55:43 in source clock time
(time zone unspecified). Use approval plus term as a proxy only. Grace
periods, a different due-date rule or reporting lags would change eligibility.
The last weekly window stops at the end of the observed July 30 cohort.

| Cutoff | Train | People | + | - | Excluded | Next | People next | Next + | Next - | Shared |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2017-07-08 | 0 | 0 | 0 | 0 | 1060 | 996 | 996 | 219 | 777 | 0 |
| 2017-07-15 | 0 | 0 | 0 | 0 | 2056 | 974 | 974 | 204 | 770 | 0 |
| 2017-07-22 | 85 | 85 | 44 | 41 | 2945 | 1124 | 1124 | 232 | 892 | 0 |
| 2017-07-29 | 252 | 252 | 109 | 143 | 3902 | 214 | 214 | 56 | 158 | 0 |

### Term coverage at the final application

| Days | Loans | People | Late | On time | Due | People due | Late due | On time due |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 15 | 919 | 919 | 208 | 711 | 335 | 335 | 125 | 210 |
| 30 | 3129 | 3129 | 673 | 2456 | 0 | 0 | 0 | 0 |
| 60 | 288 | 288 | 65 | 223 | 0 | 0 | 0 | 0 |
| 90 | 32 | 32 | 6 | 26 | 0 | 0 | 0 | 0 |

Of 4,368 applications, 335 were estimated due
before the final application. Among 18,183 matched history rows,
the audit masked 756 closure and 664 first-payment
timestamps at or after application. Counts can overlap. 9
applicants lacked history. No test dates were reconstructed. Never use
approval time as an application feature or treat late payment as default.

## Xente · payments in UTC

| Cutoff | Lag days | Train | People | + | - | Excluded | Next | People next | Next + | Next - | Shared |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2019-01-02 | 1 | 48107 | 2217 | 76 | 48031 | 777 | 6048 | 782 | 4 | 6044 | 539 |
| 2019-01-02 | 7 | 40572 | 1943 | 67 | 40505 | 8312 | 6048 | 782 | 4 | 6044 | 481 |
| 2019-01-02 | 14 | 32318 | 1627 | 55 | 32263 | 16566 | 6048 | 782 | 4 | 6044 | 410 |
| 2019-01-09 | 1 | 52444 | 2446 | 80 | 52364 | 2488 | 6471 | 939 | 11 | 6460 | 646 |
| 2019-01-09 | 7 | 48884 | 2247 | 78 | 48806 | 6048 | 6471 | 939 | 11 | 6460 | 585 |
| 2019-01-09 | 14 | 40572 | 1943 | 67 | 40505 | 14360 | 6471 | 939 | 11 | 6460 | 512 |
| 2019-01-16 | 1 | 60535 | 2723 | 92 | 60443 | 868 | 7199 | 876 | 14 | 7185 | 633 |
| 2019-01-16 | 7 | 54932 | 2480 | 82 | 54850 | 6471 | 7199 | 876 | 14 | 7185 | 560 |
| 2019-01-16 | 14 | 48884 | 2247 | 78 | 48806 | 12519 | 7199 | 876 | 14 | 7185 | 521 |
| 2019-02-06 | 1 | 85629 | 3445 | 167 | 85462 | 963 | 8697 | 1079 | 25 | 8672 | 797 |
| 2019-02-06 | 7 | 77780 | 3284 | 131 | 77649 | 8812 | 8697 | 1079 | 25 | 8672 | 745 |
| 2019-02-06 | 14 | 68602 | 2991 | 107 | 68495 | 17990 | 8697 | 1079 | 25 | 8672 | 653 |

Reserve February 6–12, the last seven complete UTC dates before the
partial February 13. Only aggregate feasibility counts were inspected.
The 25 reserved flags come from 7 customers.
The five most affected account for 23.
Treat this as a small case study. Repeated events are not independent.
Use the weekly counts above to assess development sample size.
Use January 2–22 for rolling validation. Freeze all choices before the
reserved week. January 23–February 5 separates validation from the final
week for the longest delay. For each scenario refit only on eligible
history. Never select a delay based on final results.

Across 95,662 labelled events, 193 flags belong to
54 customers. Five customers account
for 87 flags.
Compare returning and unseen customers, account for clustering and
report weeks with few positives separately. If confirmation is slower
or selectively observed, rebuild the windows before drawing conclusions.

## Reproduction

Run `python scripts/split_feasibility.py` from the project root with
the two original private archives. Python 3.14.4, pandas
3.0.3. Deterministic counts, no sampling. Archive SHA-256:

- SuperLender (trainperf and trainprevloans) `d974f5177b5fc9060c8a27bda4623d5619f61d64d0c0e3926f366a97593ac7f1`
- Xente (training) `76f6542a2b6b4a5cd70bd84c1ab3335da6040a67e86e6abff6de74e12e8aafb4`
