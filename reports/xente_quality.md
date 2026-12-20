# Xente payment quality and baseline inputs

**Proceed with exploratory ranking only.** Use the six inputs below.
Confirmation times and actual field arrival times remain unknown. No
calibrated probability or operational performance claim is supported.

## Development boundary

The private training file was filtered to event times before 23 January
2019 UTC. Later timestamps were used only to select the boundary.
The February evaluation week, intervening gap and unlabelled test file
contributed no feature statistics. Source: [field dictionary](../docs/data_dictionary.md).

- 68,602 unique transactions, 2,991 customer IDs,
  107 positive flags across 42 customer IDs.
- All 16 fields match the supplied definitions by name. No parsed missing
  values or duplicate transaction keys. Currency UGX, country code 256.
- Signed amounts range from -1,000,000.00 to 8,600,000.00 UGX.
  Median absolute amount 1,000.00, 99th percentile
  80,000.00. Preserve extremes. Fit any scaling on training only.

## Amount versus Value

Absolute gap in UGX. One shilling is a diagnostic boundary, not a correction.
The largest gap is 33,000.00 UGX. The file does not explain why.
Keep the original amount, exclude Value and the gap, and retain the rows.
Do not infer fees, rounding, fraud or losses from the difference.

| Category | Events | Exact | Above 0 to 1 | Above 1 |
| --- | --- | --- | --- | --- |
| airtime | 32745 | 32745 | 0 | 0 |
| data_bundles | 1344 | 1344 | 0 | 0 |
| financial_services | 31843 | 31614 | 229 | 0 |
| movies | 168 | 1 | 0 | 167 |
| other | 2 | 2 | 0 | 0 |
| ticket | 205 | 205 | 0 | 0 |
| transport | 21 | 21 | 0 | 0 |
| tv | 934 | 826 | 0 | 108 |
| utility_bill | 1340 | 4 | 0 | 1336 |
| All | 68602 | 66762 | 229 | 1611 |

## Identity and time

8 of 2,900 account IDs map to multiple
customers. The largest maps to 1,994. No account-based identity
merges or shared-account fraud rules. 328 events share a
timestamp with another event for the same customer. Exclude all simultaneous
events from each other's history. 11,148 rows have no
observed event in the prior day. Zero can reflect incomplete early history.

## Frozen exploratory contract

amount_abs, is_credit, hour_utc, weekday_utc, prior_1h, prior_24h. One row per transaction. Positive Amount denotes
a debit, negative a credit. Hour and weekday use UTC (Monday = 0).
Counts cover [start minus window, start) by customer, irrespective of labels.
They assume immediate event availability. Replay from ingestion timestamps
if available. Keep IDs outside predictors. Compare against a one-hour count
rule at equal review budgets. Use only historical events for warm-up.

Use the January 2, 9 and 16 development windows and the 1/7/14-day gaps
in [the timing report](split_feasibility.md). Keep model selection inside
development. No separate calibration window has been established. Report
rank metrics, reserve February 6–12, and avoid treating flags as independent.

## Rebuild

Run python scripts/xente_quality.py from the project root. Python
3.14.4, pandas 3.0.3, NumPy 2.4.6.
No sampling, row exports or model training. See the timing report for
the archive fingerprint.
