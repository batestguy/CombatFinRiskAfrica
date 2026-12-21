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
| AccountId | Account identifier. Excluded because links span multiple customers |
| SubscriptionId | Subscription identifier. Excluded pending relationship checks |
| CustomerId | Groups prior observations only. Never an input category |
| CurrencyCode | UGX. Validate units only |
| CountryCode | 256. Validate geographic code only |
| ProviderId | Item provider. Defer until routing time is known |
| ProductId | Purchased item. Defer to a separate incremental comparison |
| ProductCategory | Product group. Defer alongside product ID |
| ChannelId | Customer channel. Defer pending availability checks |
| Amount | Signed UGX. Use magnitude and negative-sign indicator |
| Value | Documented absolute amount. Exclude due to discrepancies |
| TransactionStartTime | UTC event start. Use for hour, weekday and strictly earlier activity |
| PricingStrategy | Merchant pricing class. Exclude until timing is clear |
| FraudResult | Provider flag, 1 fraud and 0 unflagged. Outcome only. Adjudication and reporting delay undocumented |

[Quality audit](../reports/xente_quality.md) and [timing protocol](../reports/split_feasibility.md).
All feature eligibility assumes customer, amount and event time are visible at start.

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
assumes immediate observation. Predictive value remains untested.

## SuperLender | separate credit study

[Provider](https://zindi.world/competitions/data-science-nigeria-challenge-1-loan-default-prediction/data).
Likely Nigerian, unconfirmed. Competition restrictions apply. One repeat
loan per systemloanid, grouped by customerid. July 2017 application times
have no documented timezone. Good means settled on time and Bad means late.
Approval plus term in days is a timing proxy only. Training remains on hold.
