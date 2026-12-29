# Phase 4 — Advanced risk intelligence and portfolio enhancement

**Status — Stages 1–8 built and verified locally (29 December 2026).** Human-intervention gates remain open for live DeepSeek billing reconciliation, dated credit records, qualified legal review, external hosting/security approval, and publication. This file authorizes no spending, data acquisition, or deployment.

[Try the fictional demo](https://batestguy.github.io/CombatFinRiskAfrica/) · [Review the evidence](portfolio_evidence.md) · [Read the research decision](../reports/decision_brief.md)

## What the assessment found

**Start by making the existing work easier to find.** A recruiter can open a flagged payment, inspect the evidence and replay the rules. It takes more effort to find the comparisons behind those rules, see what happens when review capacity falls, or understand why credit training stopped. An executive overview should connect those questions to the underlying evidence before the project adds more models.

The working portfolio assessment was **8.3/10 overall** and **5.5/10 for production readiness**. These are subjective judgments from a project review. They are neither independent ratings nor measures of model accuracy. Use the checks below to judge progress. No score increase is promised.

| Area | Review score out of 10 | What informed the judgment |
|---|---:|---|
| Business problem | 9.5 | The project asks which payments a team with limited review capacity should investigate. |
| Statistical methods, responsible AI, testing, documentation, interface and recruiter presentation | 9 each | Time-aware comparisons, human review, replay, recovery, a branded demo and a narrated walkthrough. The longer recording remains local. |
| Data engineering, exploration, feature engineering, model operations and architecture | 8.5 each | Separate research pipelines and decision-time checks. Monitoring and recovery use fictional data. |
| Fraud modelling | 8 | The [January comparison](../reports/xente_ranking.md) and [arrival-time evaluation](../reports/xente_policy_v1.md) show why staffing and timing matter. Evidence does not consistently favor replacing the amount rule. |
| Agent workflows and deployment | 7 each | The local investigation pauses for human review. The public page runs in the browser. The backend remains local. |
| Generative AI | 6.5 | The [offline evaluation](../reports/ai_evaluation.md) checks templates and simulated responses. Live performance remains unknown. |
| Credit modelling | 5.5 | The [timing audit](../reports/split_feasibility.md) found insufficient outcome coverage across terms. No credit model was validated. |

The same review estimated portfolio fit by role on a ten-point scale. These ratings describe the evidence a recruiter can see, rather than the author's qualifications.

| Data analyst | Risk analyst | Data scientist | Data engineer | Machine learning engineer | AI engineer |
|---:|---:|---:|---:|---:|---:|
| 9.3 | 9.1 | 8.5 | 8.2 | 8.0 | 7.4 |

For an analyst or risk role, lead with the capacity decision and its consequences. For a data science role, show the comparison design and excluded future information. For engineering roles, show the [architecture](architecture.md), tests and [recovery procedure](runbook.md). Explain which steps were demonstrated locally.

## Proposed stages

### 1. Executive overview and navigation

**Question — What needs attention, and where is the evidence?** Give recruiters and risk managers an overview with routes to fraud, credit, payment investigation, model performance, monitoring, Copilot, architecture and methodology. Reuse the existing case screen and architecture viewer. Start with review volume, queue workload, reasons for referral and capacity. Show rates, geography or exposure only where the data support them.

**Check** — A visitor can move from a summary to the underlying cases or report and return without losing context. Reconcile every total against its source. Label dates, units, denominators, missing outcomes and fictional examples. Test keyboard navigation, narrow screens and empty results. A credit status panel explains the hold.

### 2. Decision explanations and what-if analysis

**Question — Which rule actually triggered review?** Show contributions from amount and prior activity separately from independent triggers. Let visitors change the amount, prior count and threshold in a copy of a fictional case. Consider SHAP explanations only for a suitable validated model.

**Check** — FR-1048 earns 40 points for amount and 40 for activity. Raising the threshold from 80 to 81 still routes it to review because five earlier payments trigger the frequency rule. Show a counterexample without that trigger. Replaying the original must give the same result after every experiment. Never display points as probabilities.

### 3. Financial impact and capacity simulation

**Question — What changes when review capacity falls?** Extend the [capacity exercise](release_review.md#what-changes-when-weekly-review-capacity-halves) with editable assumptions for prevalence, review cost, transaction value, detection, recovery and false positives. Show estimated costs, potential benefit, customer burden and break-even conditions in a named currency and period.

**Check** — Reproduce the change from 70 to 35 weekly slots and distinguish 35 fewer reviews from fraud losses. Publish the arithmetic and assumptions. Check zero capacity, zero recovery and sensitivity to uncertain inputs. Label every estimate as a scenario. Do not claim prevented losses.

### 4. Evidence-based Copilot investigations

**Question — Can the assistant justify a draft and stop when evidence runs out?** Connect one read-only investigation workflow to approved evidence, validation, fallback and a human decision. Show the sources and checks. Evaluate specialized agents only if they improve a defined task over the single workflow.

**Check** — Reject invented facts, refuse unsupported legal answers, prevent unauthorized resumption and demonstrate that accepting a draft sends nothing. Compare offline, simulated and live results separately. Follow the [pilot handoff](copilot_handoff.md). Paid calls stay paused until the original usage is reconciled, clearance is confirmed and prices are rechecked under the cumulative USD 2 cap. Never reset the ledger. Keep weekly news searches disabled.

### 5. Credit data readiness and conditional modelling

**Question — Could a lender have known the outcome at the time of training?** Seek authorized data with application dates, terms and dated outcomes. Keep SuperLender repeat-loan lateness distinct from default. Nigerian origin is inferred. If the audit passes, start with a scorecard or logistic baseline before comparing tree models.

**Check** — Require mature training labels across terms, a later untouched evaluation period, training-only transformations and independent review. Report calibration, discrimination, uncertainty and subgroup burden. Estimate default or loss only with suitable definitions, exposure and recovery data. If evidence is insufficient, publish an updated feasibility decision and keep scoring on hold.

### 6. Fraud network analysis

**Question — Which recorded relationships warrant investigation?** Explore repeated identifiers, shared devices or merchants and connected groups only when the source supports those links. Use a labelled fictional network for public demonstrations.

**Check** — Trace every edge to a permitted event available at decision time. Explain why sharing an identifier alone does not establish fraud. Never join identities between Ugandan Xente and SuperLender. Preserve the completed February evaluation. Any new performance claim requires fresh untouched data and independent review.

### 7. Isolated hosted demonstration

**Question — Can a visitor safely try a persistent review?** Propose a separate fictional service with reviewer and lead roles, case history, reset, API documentation and health checks. Keep the static demo available as a fallback.

**Check** — Obtain hosting and cost approval plus an independent security review before deployment. Verify access denial, separation between visitors, retry safety, restart recovery and reset. Visitors must have no access to private records, credentials, paid requests or real notices. A successful demo does not authorize operational use.

### 8. Recruiter walkthrough and independent evaluation

**Question — Can a new visitor explain a decision and its limitations?** Connect the walkthrough, investigation, model evidence, Copilot, system diagram, methodology, executive summary and repository. Review publication rights before uploading the longer local video or any new asset.

**Check** — Ask an independent reviewer to find the 81-point example, explain the credit hold and distinguish public, local and paused features. Record failures, correct them and repeat the affected checks. Verify links, captions, mobile layout, accessibility and hosted checks on the released revision.

## Local completion status (29 December 2026)

| Stage | Local artifact | Status | Open human gate |
|---|---|---|---|
| 1. Executive overview & navigation | `docs/phase4_metric_inventory.md`, `#view-overview` in `prototypes/editorial.html` & `desk.html` | Built & verified locally | Publication to GitHub Pages (awaiting authorization) |
| 2. Decision explanations & what-if | `src/serving/whatif.py`, `tests/test_whatif.py`, `#p4-stage2` in payment review | Built & verified locally | None (fictional demo) |
| 3. Financial impact & capacity sim | `src/models/fraud/capacity_sim.py`, `scripts/capacity_scenario.py`, `#view-capacity` | Built & verified locally | Real cost/recovery data before operational use |
| 4. Evidence-based Copilot trace | `src/copilot/investigation.py` (`trace_investigation`), `#view-copilot-lab`, `reports/ai_evaluation.md` | **Verified offline (90/90) & live (6-topic probe: 3/6 exact, 3/6 safe fallback, 0/6 leaked)** | `82/89` remaining eval prompts pending (under `$2` cap) |
| 5. Credit readiness & benchmark | `src/models/credit/readiness.py`, `reports/credit_readiness_decision.md` (SuperLender **ON HOLD**), `scripts/credit_benchmark.py` + `reports/credit_benchmark.md` (Lending Club CC BY 4.0) | **Completed** (intl benchmark validated: LightGBM AUC `0.6685` on `518,334` 2016–2018 test loans) | Authorized Nigerian multi-term dated cohort to lift SuperLender HOLD |
| 6. Fraud network analysis (fictional) | `src/models/fraud/network_demo.py`, `reports/fraud_network_assessment.md`, `#view-network` | Built & verified locally (fictional) | Permitted timestamped links & untouched data for any real claim |
| 7. Isolated hosted demo (free tier) | `src/serving/sandbox.py`, `Dockerfile.sandbox`, `render.yaml`, `docs/stage7_hosted_demo_proposal.md` | **Container built & verified locally** (HF Docker returned 402 PRO-only) | Owner runs `render login` / imports `render.yaml` on Render Free Tier |
| 8. Recruiter walkthrough & package | Updated `docs/presentation.html`, `CombatFinRiskAfrica.zip`, `docs/portfolio_evidence.md` | Built, verified & preparing GitHub + Pages release | Optional upload of local 5-min video |

## Next decision

All locally achievable Phase 4 work is built and verified. Proceed only after owner direction on the open human-intervention gates listed above (saving/publishing, live billing reconciliation, credit data acquisition, legal clause review, or external hosting). Record decisions and evidence in sections 17 and 18 of the [master plan](../Naija%20Fintech%20Project.txt).
