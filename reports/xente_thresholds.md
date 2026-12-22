# Arrival-order sensitivity · initial study

This pilot used 2–8 January for selection, allowed a week for assumed
outcome reporting, then refitted for 16–22 January. It reused a numeric
cutoff across fitted models. The scores have no probability interpretation.
Selection minimised illustrative missed-flag and unflagged-review costs
under daily capacity. Full days and turned-away qualifying payments are
different quantities. Unused slots expire at midnight UTC.

The pilot cannot establish stability or incremental value over a simple
rule. The [rolling comparison](xente_policy_v1.md) addresses both questions
on the same arrival streams. It remains exploratory. Reproduce the pilot
locally with `python -m scripts.xente_thresholds` and draw the diagnostic
with `python -m scripts.plot_xente_thresholds` in the ranking environment
with matplotlib 3.11.1. Preserve private outputs.
