# Fictional payment monitoring rehearsal

**The same 50 hits covered a smaller share of flags after amounts doubled.**
Both the fixed logistic model and the amount ranking produced the counts
below. This is a software check. The artificial flags follow the amount
rule directly, so these figures cannot measure real fraud detection.

| January 2019 UTC | Median amount (UGX) | Available flags | Hits per available review | Share of available flags found |
| --- | ---: | ---: | ---: | ---: |
| 9–15 | 4,784.50 | 110 | 50/50 | 50/110 (45.5%) |
| 16–22 | 9,569.00 | 288 | 50/50 | 50/288 (17.4%) |

At each weekly close, 480 of 672 outcomes were available. The remaining
192 included 20 of the 70 reviews per method. Pending payments count
toward workload only. All 16 fictional customers had available flags
in each week. The weeks reuse the same simulated events with altered
amounts. They cannot support independent statistical inference.

## How to reproduce

Run from the project root with Python 3.12 and uv.

```sh
uv run --no-project --isolated --python 3.12 --with-requirements requirements-monitoring.txt python -B -m unittest discover -s tests -p test_monitor_synthetic.py
uv run --no-project --isolated --python 3.12 --with-requirements requirements-monitoring.txt python -B -m scripts.monitor_synthetic
```

Open [the local drift report](../data/synthetic_monitoring/drift.html)
after generation. The adjacent summary.json contains the performance
counts and settings. Both files stay local and are replaced on rerun.
To retain a verified history of fresh summaries, follow the
[local tracking instructions](../docs/synthetic_checks.md#track-monitoring-locally).

The [fixture](../docs/data_dictionary.md#fictional-training-check) uses
seed 42. Fit the scaler and logistic model once on 1,344 payments before
January 2 UTC. Rank ten payments after each UTC day ends for each method.
Break ties by earlier time. The second week repeats the first schedule
with new keys and twice the amounts. Recompute flags above 7,500 UGX.
Reveal labels only when event time plus 48 hours precedes the weekly
cutoff. A label arriving exactly at cutoff remains pending.

Evidently 0.7.15 reported normalized Wasserstein distances of 1.742 for
amount and 1.019 for model score across all payments. The illustrative
threshold of 0.1 checks whether the injected amount change is detected.
It has no operational approval. The report uses the first week as the
reference. Neither week is part of the historical evaluation.
