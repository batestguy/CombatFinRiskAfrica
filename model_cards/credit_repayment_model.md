# SuperLender repayment feasibility card

**Decision on 27 December 2026 — withhold scoring.** No fitted version exists.
The intended outcome is late settlement of a repeat loan at application.
Nigerian origin is inferred. The July 2017 snapshot has 4,368 labelled loans.
Only 335 could be due by the final application, even assuming immediate
reporting. Every one of those has a 15-day term. Selecting them would leave
longer terms unrepresented. The settlement flag does not date its availability.

The [feature build](../docs/credit_build.md) tests loan keys, complete joins
and the exclusion of future repayments. One row per borrower applies only
to this snapshot. Keep location and bank identifiers out of scoring. They
may reveal geography or disadvantage groups. No subgroup safety, calibrated
probabilities, reason codes or decision thresholds have been established.

Reopen with permission and dated outcomes across terms. Audit reporting
delays, repeated borrowers, missingness and subgroup coverage. Separate
training, calibration and later evaluation by time, then independently
review proxy effects and errors before considering any use.

[Timing evidence](../reports/split_feasibility.md) · [Outcome definitions](../docs/label_provenance.md)
