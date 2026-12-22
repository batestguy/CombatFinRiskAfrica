# Stage 5 · Comparing arrival-time rules

**Keep the amount rule as the reference.** The [rolling study](xente_policy_v1.md)
did not establish a consistent operational benefit from the more complex
policy. A fixed cutoff is unsupported. Neither policy is approved for use.

## How to read the comparison

Compare the same arrivals under the same daily limit, cost ratio, assumed
label delay and customer rule. Each policy chooses a cutoff using earlier
weeks. Preserve the original queues. For a candidate relative to amount:

- Extra reviews equal candidate-only admissions minus amount-only admissions.
- Extra hits equal flags gained minus flags lost.
- Extra unflagged reviews equal extra reviews minus extra hits.
- Change in cost equals extra unflagged reviews minus the missed-flag cost
  ratio times extra hits. Negative values favour the candidate.

Break missed flags into those below the cutoff, suppressed by the customer
rule and blocked by exhausted capacity. A higher rank on a completed day
cannot move a payment that arrived after the final slot into the earlier
queue. Comparing two capacities also changes the chosen cutoffs. The
comparison therefore cannot isolate the causal effect of staffing.

## Checks and limits

Run `python -m scripts.review_baselines` in the ranking environment with
matplotlib 3.11.1 after the authorized development run. It verifies all
six methods across 72 matched settings against the existing cost, flag and
workload totals. The local heat map holds the missed-flag cost ratio at
ten and distinguishes payment slots from a one-review-per-customer-day
policy. Its outlined cell is the prespecified primary comparison.

Each scenario reuses historical data. Treat reversals as evidence that
the conclusion depends on assumptions. Do not use the count of favourable
scenarios as a win probability. The [protocol](../docs/xente_policy_validation.md)
remains fixed. The next review should inspect reliability bins, cutoff
drift and selection uncertainty without choosing a cutoff from test labels.
