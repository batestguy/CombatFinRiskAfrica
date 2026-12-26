# CombatFinRiskAfrica data dictionary

## Xente | Uganda

[Provider](https://zindi.world/competitions/xente-fraud-detection-challenge/data).
Source definitions from Xente_Variable_Definitions.csv in the private archive.
Competition terms restrict redistribution. Keep files private. One payment
event per TransactionId. The labelled training file covers November 2018
to February 2019. The quality report uses only events before January 23 UTC.

| Field | Meaning and baseline use |
|---|---|
| TransactionId | Unique event key for alignment only |
| BatchId | Processing batch. Excluded because assignment time is unclear |
| AccountId | Account identifier. Descriptive audit only pending provider clarification |
| SubscriptionId | Subscription identifier. Descriptive audit only pending provider clarification |
| CustomerId | Groups prior observations only. Never an input category |
| CurrencyCode | UGX. Validate units only |
| CountryCode | 256. Validate geographic code only |
| ProviderId | Item provider. Defer until routing time is known |
| ProductId | Purchased item. Defer to a separate incremental comparison |
| ProductCategory | Product group. Defer alongside product ID |
| ChannelId | Customer channel. Defer pending availability checks |
| Amount | Signed UGX. Preserve source precision. Use magnitude and negative-sign indicator |
| Value | Documented absolute amount. Exclude due to discrepancies |
| TransactionStartTime | UTC event start. Use for hour, weekday and strictly earlier activity |
| PricingStrategy | Merchant pricing class. Exclude until timing is clear |
| FraudResult | Provider flag, 1 fraud and 0 unflagged. Outcome only. Adjudication and reporting delay undocumented |

[Quality audit](../reports/xente_quality.md) and [timing protocol](../reports/split_feasibility.md).
All feature eligibility assumes customer, amount and event time are visible at start.
See the [link audit](../reports/xente_links.md) for timing and interpretation limits.

In the [ranking comparison](../reports/xente_ranking.md), amount means
absolute UGX for the rule and log(1 + absolute UGX) for fitted models.
The reduced model keeps the sign only. A hit requires selection of the
flagged payment. A covered customer-day means any selected payment and
any flagged payment share a customer and UTC date. This retrospective
measure cannot establish that an earlier review would detect later fraud.

### Time since the previous observed payment

Run `python scripts/xente_elapsed.py` with the private archive. The audit
used Python 3.14.4 and pandas 3.0.3 with the existing development cutoff.
For each TransactionId, elapsed_seconds measures the gap to the latest
strictly earlier UTC start for the same CustomerId. Simultaneous payments
share the same history. Without an earlier observation, leave the gap
missing and set no_history to true. This can reflect limited data history.

Chronological replay matched all 68,602 payments. Of 328 payments sharing
a customer and timestamp with another payment, 17 had no earlier history.
Overall 3,004 lacked history. The other 65,598 had a median gap of 125
seconds and a minimum of one second. Synthetic tests checked reordered,
simultaneous and future rows. Arrival times are unavailable, so this
assumes immediate observation. The [January comparison](../reports/xente_ranking.md)
found no consistent gain from adding elapsed time and missing-history status.

## SuperLender | separate credit study

[Provider](https://zindi.world/competitions/data-science-nigeria-challenge-1-loan-default-prediction/data).
Likely Nigerian, unconfirmed. Competition restrictions apply. One repeat
loan per systemloanid, grouped by customerid. July 2017 application times
have no documented timezone. Good means settled on time. Bad means not settled on time.
Approval plus term in days is a timing proxy only. Training remains on hold.

See [label provenance](label_provenance.md) for both source definitions,
positive-class conventions and open provider questions. The [integrity
audit](../reports/data_integrity.md) measures repeated records and amount discrepancies.

### July application history features

The [private build](credit_build.md) projects systemloanid, customerid and
creationdate from trainperf and trainprevloans. Times retain source clock
values. The source lacks receipt times, so available_at assumes immediate
observation at creation. A later receipt time would delay eligibility.

In feature_credit_pit, loan_id identifies one application and application_at
is its creation time. prior_applications counts distinct earlier history
loans for that borrower with both creation and availability strictly before
application_at. latest_prior_at is the latest eligible creation time.
Zero and a missing timestamp mean no observed prior history. No repayment
outcome, future closing date or identifier is a predictor.

## Fictional training check

`scripts/check_synthetic_training.py` generates one payment per unique
TransactionId every 15 minutes from 2018-12-19 through 2019-01-15 UTC.
The Uganda payment schema is illustrative. No external records or data
licence are involved. Seed 42 generates amounts of 1–10,000 UGX and
customer numbers 0–15. A label of one means amount above 7,500 UGX by
construction. This tests software only. The seven-day delay excludes
outcomes at or after 2019-01-02 00:00 UTC from the January 9 fit.

The [fictional monitoring rehearsal](../reports/synthetic_monitoring.md)
copies January 9–15 into January 16–22 with new transaction and batch
keys, doubles amounts and reapplies the flag rule. Simulated availability
is transaction time plus 48 hours. Both periods use UTC.
