# Methods audit · Phase 2

The credit timing hold remains appropriate. The completed-day fraud
comparison used rolling fits, while the cutoff pilot used one selection
period. The [forward replay](xente_policy_v1.md) subsequently tested the
full selection procedure. The [workspace review](../docs/workspace_review.md)
records four workflow corrections and the independent recheck. The full
audit with nonpublic diagnostics remains local.

## Phase 1 · Data and lending

### What the records support

I checked the original loan archive against the recorded fingerprint and recomputed the core counts. There are 4,368 repeat-loan applications and 18,183 matched history records. Nine applicants lack history. No prior loan ID overlapped a current loan ID. I confirmed 756 closures and 664 first payments at or after application. Those two groups can overlap. Of the 335 estimated due by the last application, all had 15-day terms. The 3,129 thirty-day loans contributed none. The [timing code](../scripts/split_feasibility.py#L46-L59) correctly hides repayments at the cutoff.

The hold is the correct result. July can support a timing audit. The presence of eventual labels does not establish when they became knowable. Random cross-validation, synthetic cases, or interpreting due date as confirmation would not repair that problem.

| Before training | Required evidence and test |
|---|---|
| Define whom the model serves | Restrict claims to observed repeat-loan borrowers under the historical acceptance policy. Quantify applications, rejections, approvals, disbursements and missing outcomes separately. Never impute rejected applicants as bad. [Selection bias in credit scoring](https://www.sciencedirect.com/science/article/pii/S0950705120301660) |
| Define the outcome | Document contractual due date, grace, partial settlement, rollover, rescheduling, write-off, dispute and the time the label became final. Keep late repayment distinct from default and loss. Show matured and censored denominators by origination month and term. |
| Rebuild what was knowable | Record event time, ingestion time and revision time. At each application select only information already available. Keep approval fields out of predictors. Test late corrections, withdrawals, time zones, nulls, duplicates and row counts before and after joins. |
| Support repeated loans | The current [many-to-one join](../scripts/split_feasibility.py#L46-L54) assumes one current loan per customer. With longer histories, join as of each application ID, exclude the current loan, and restore one row per application. Test two applications by one borrower with a repayment between them. |
| Compare fairly | Start with mature cohort prevalence and a simple logistic baseline. Compare a tree using the same windows, realistic missingness and point-in-time data. Justify any monotonic restriction. Evaluate by term, vintage, repeat depth and borrower overlap. |
| Separate prediction from decisions | On adequate later samples check discrimination, reliability curves with bin counts, calibration intercept and slope, Brier score and decision costs. Fit calibration on separate forward predictions. Keep a later policy-selection window and untouched evaluation. Flexible isotonic calibration is fragile with sparse data. [Probability calibration](https://scikit-learn.org/stable/modules/calibration) |
| Validate reasons | Test direction, stability under correlated fields, missing inputs and local policy mapping. A feature attribution cannot establish a cause or automatically become an adverse-action reason. [Kumar et al.](https://arxiv.org/abs/2002.11097) |

The Phase 1 plan also calls for reproducible raw, cleaned and feature tables, a rebuild command and reviewed credit limitations. I found scripts and tests, but no complete versioned table pipeline, credit limitations card or dedicated label provenance record. A short hold card can document the unsupported population and data needed now. Preparatory work need not imply training. [Basel credit risk principles](https://www.bis.org/bcbs/publ/d595.htm) provide a governance benchmark only.


## Phase 2 · Evidence still required

- Confirm how unreviewed payments receive outcomes, when labels become
  available and which events can be revised. Uniform lags cannot repair
  selective verification. [Fraud learning under delayed supervision](https://boracchi.faculty.polimi.it/docs/2017_FraudsTNNLS.pdf)
- Keep queue decisions chronological and check simple rules under the
  same budget. Model selection can overfit repeatedly used periods.
  [Selection bias](https://www.jmlr.org/papers/v11/cawley10a.html)
- Treat customer resampling as sensitivity conditional on fitted scores
  and fixed queues. Obtain fresh periods for operational conclusions.
- Validate score calibration separately. Distinguish age since creation,
  current queue wait, handling time and service latency. Test actual
  analyst tasks and browser zoom. [W3C text resizing](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html)

## Fairness, regulation and scope

Start the harm assessment alongside validation. Waiting for a final model risks overlooking who bears the review burden. The [fairness assessment guide](https://fairlearn.org/main/user_guide/assessment/perform_fairness_assessment.html) supports starting with people, harms and relevant intersections.

- **Fraud.** Compare selection per payment, customers reviewed at least once, repeat reviews, unflagged reviews per 1,000 unflagged payments, missed flags, decision delays and overrides. Examine channel, product, history depth and amount band where permitted. Separate raw score effects from queue allocation and human disposition. Include counts, coverage and uncertainty. These are operational slices. They cannot establish protected-group parity.
- **Credit.** Document access to applications and approvals before attempting outcome comparisons. Treat absent attributes and missing rejected outcomes as limits. Never infer sensitive identities from customer IDs, location or channel. Predefine small-cell suppression and review publication rights. Track remediation, retest and appeal outcomes.
- **Legal mapping.** Separate the inferred Nigerian lending context, Ugandan payments, location of processing, operator licence, product and proposed deployment. The [Nigeria Data Protection Act, section 37](https://ndpc.gov.ng/wp-content/uploads/2024/03/Nigeria_Data_Protection_Act_2023.pdf#page=24) concerns qualifying solely automated decisions. Document who can change a decision and how a person can challenge it. Check the [FCCPC implementation update](https://fccpc.gov.ng/fccpc-resumes-digital-lending-regulation/), [CBN consumer protection text](https://www.cbn.gov.ng/out/2019/ccd/cbn%20consumer%20protection%20regulations.pdf) and [Ugandan privacy regulations](https://pdpo.go.ug/media/2022/03/Data_Protection_and_Privacy_Regulations-2021.pdf) for the applicable fact pattern, amendments and current status. Record clause, scope, effective date, evidence, exception, reviewer and remedy. This is a source shortlist. No determination of applicability, compliance or statutory 30-minute deadline has been made.
- **Permissions.** Record separate authorization for source access, operational linkage, labels, code, new aggregate publications, fitted artifacts and hosted processing. No public release of new results follows from this review.

## Phase 3 · Readiness review only

The following items are planned work. Their absence is expected at this stage. Keep Phase 3 on hold.

| Before advancement | Acceptance evidence |
|---|---|
| Reproduction and version control | Clean synthetic setup without private archives, separate pinned environments, reviewed training snapshot, source and feature versions, model and policy identifiers, manifest and reproducible prior decisions. Resolve any difference between research and serving features before integration. [Training and serving consistency](https://developers.google.com/machine-learning/guides/rules-of-ml/) |
| Independent validation and monitoring | Specify allowed uses, owners, independent challenge, limits and rollback triggers. Monitor immediate schema, missingness, feature delay, score, alert, queue and fallback shifts separately from delayed mature outcomes, subgroup burden and adjudication coverage. Rehearse rollback and recovery. [Federal Reserve model risk guidance](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm) is a comparative benchmark, not local law. |
| Operational controls | Confirm least privilege per case, credential rotation, retention, redaction, backup restoration, failure recovery and load testing. Separate service processing from end-to-end latency and quantify error rates. Review [OWASP API controls](https://owasp.org/API-Security/editions/2023/en/0x11-t10/). |
| Stress testing | Use justified shocks and exposure units. Separate scenario arithmetic from forecasting. Withhold default and loss estimates until suitable outcomes, exposure and recovery evidence exist. |
| Copilot | Keep scoring independent. Freeze the proposed 100 questions and relevant source versions before development exposure. Include stale clauses, unsupported explanations, wrong-case access, injection and budget exhaustion. Report each capability's numerator and denominator, severity, abstentions and human adjudicator agreement. Keep mock and live evidence separate. No hosted calls here. [NIST AI risk framework](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf) |
