# Where the outcome labels come from

Phase 2 correction 2 · 22 December 2026 · Local research only

## Xente payments · Uganda

[Zindi's Xente data description](https://zindi.world/competitions/xente-fraud-detection-challenge/data)
and the archive's Xente_Variable_Definitions.csv identify FraudResult as
the transaction flag. The challenge maps 1 to fraud and 0 to non-fraud.
Our reports use **flagged** and **unflagged** because the mechanism for
confirming or clearing a payment is undocumented. The source population
is a platform sample. The labelled training file covers 15 November 2018
through 13 February 2019. This audit uses events strictly before
23 January 2019 UTC. The hidden-label competition test is excluded.

All 68,602 in-scope payments have a binary value. Of these, 107 carry a
flag. Completeness of the field cannot establish independent investigation
of every payment. The extract supplies event start, without observation,
investigation, chargeback, correction or final outcome times. The assumed
1, 7 and 14 days describe possible reporting delays. None establishes
that negative outcomes have matured. Do not derive truth from a simulated
reviewer's disposition, a model score, amount or shared identifier.

## SuperLender repeat loans · country inferred

[Zindi's loan data description](https://zindi.world/competitions/data-science-nigeria-challenge-1-loan-default-prediction/data)
defines Good as settled on time and Bad as not settled on time. The
competition submission uses Good = 1. The timing audit counts **Bad**
as the adverse event. Its positive class is the reverse of the submission
target. Bad cannot distinguish eventual late settlement from nonpayment.
No default or lifetime loss measure follows. The [challenge context](https://zindi.world/competitions/data-science-nigeria-challenge-1-loan-default-prediction)
suggests Nigeria. Cohort origin remains unverified.

The 4,368 current applications span July 2017 in unspecified source time.
The available repayment dates describe prior loans. Approval plus term is
a due-date proxy. Before the last application only 335 loans met that
proxy, all at 15 days. These are eventual labels grouped
by estimated due date. Neither group establishes when the label was available.
Keep credit training suspended. Do not infer outcomes for rejected or first-time
applicants or match borrower identities to Xente.

## Evidence to request before operational claims

| Owner | Evidence needed | What remains blocked |
|---|---|---|
| Xente data steward | Sampling frame, inclusion of failures, who investigates unreviewed payments, source of each flag, dispute and reversal rules, confirmation and revision times, observation end | True fraud recall, clearance rates and mature performance |
| Xente payment operations | Processing batch definition, separate payment versus retry or fee posting, stable parent key and availability time | Episode counts, deduplication, incident-level burden |
| Xente finance or data steward | Definitions and decimal scale of Amount and Value, fees, rounding, credits and reversals, time each field becomes final | Amount substitution, conversion to integer inputs and loss estimates |
| Loan provider | Geography, acceptance population, zone, contracted due dates, grace, partial payments, extensions, outcome maturity and correction dates | Credit modelling and generalization beyond repeat loans |

These questions are recorded for a future authorized request. No contact
was made. Check licence and release permission per artifact. Continue to
keep individual records and generated private charts local. See the
[integrity audit](../reports/data_integrity.md) and [timing checks](../reports/split_feasibility.md).
