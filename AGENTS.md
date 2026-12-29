# CombatFinRiskAfrica

An End-to-End Credit Risk and Fraud Decisioning Platform for African Fintech

## Start and finish

Read this guide and `Naija Fintech Project.txt` before substantial work.
Check sections 00 and 17–19. Plan by phase and stage without delivery dates
or duration estimates. Start tasks only when the owner requests them.
Check prerequisites and wait for direction before starting another task. Preserve
owner changes. Before finishing, update status, checks, evidence, failures,
open questions and next action. Distinguish proposals from decisions.

The Phase 2 service serves prototypes/editorial.html at the root. Edit
payment_review.html and the design inputs, then rebuild both offline
layouts with python scripts/build_review_prototypes.py.
Private news preview is data/private/naira/review.html. Keep it local.
Keep the weekly search disabled. Revisit the public news workflow in
Phase 3 stage 3 on owner request. See sections 05, 11 and 18.
Read docs/workspace_review.md for the independent recheck and integration.
For the Phase 2 correction order read reports/methods_audit.md and the
latest handoff in section 18. Phase 2 closed for research and the local
demo. Phase 3 stage 1 closed for the local fictional demo only.
Phase 3 stage 2 passed for fictional packaging and hosted automation.
Stage 3 offline checks and Stages 4–5 fictional deliverables passed.
For the current handoff see section 18 and docs/release_review.md.
Verify hosted checks against the exact revision being handed over.
Rebuild the portable presentation with python -m scripts.package_demo
after both prototypes. See README.md for the packaging environment.
Read docs/release_review.md. Phase 4 Stages 1–8 are built and live on GitHub Pages and Render Free Tier (combatfinrisk-sandbox.onrender.com). Live DeepSeek 6-topic probe completed (3/6 exact, 3/6 caught & reverted, 0/6 leaked; $0.74 left under $2 cap). Do not reset the ledger. Lending Club CC BY 4.0 international credit benchmark is verified separately while SuperLender stays ON HOLD. Owner internal legal self-review is recorded in docs/clause_review.md (not counsel).
Read docs/copilot_handoff.md before Copilot work, docs/compose_demo.md for packaging,
reports/stage1_closeout.md and docs/synthetic_checks.md for the
release checks. Keep training and
service environments separate. Keep the registry, fitted files and
generated reports local. The JJMB logo stays on its local branch.
Start with python -m scripts.check_demo_replay.
Run the offline service demonstration with python -m scripts.demo_review.
Read the last entry in section 18 and docs/payment_review.md.
Keep data/private/ local. Keep the January card in model_cards/xente.md
separate from the local private draft. Never regenerate a missing reserved
report. Request the original only if a later task requires it.

For the development comparison read `reports/xente_ranking.md` and
`docs/fraud_methods.md`. Reproduce with Python 3.12 and the separate
`requirements-ranking.txt` environment using `python scripts/xente_ranking.py`.
Keep generated tables local. Follow docs/xente_protocol.md. The reserved run is complete.
Preserve reports/xente_reserved.csv privately. Do not rerun or tune on this week.

## Evidence and privacy

Use graphs and direct annotations in dashboard work and subsequent tasks
when they clarify the evidence. Label units, periods and denominators.
Keep restricted results in local views only.

Keep SuperLender repeat-loan lateness separate from Xente payment fraud.
Nigerian origin is inferred for SuperLender. Xente is Ugandan. Never link
identities across sources. Use genuine records for primary evaluation.
Use labelled synthetic examples for tests and public demonstrations.
Keep restricted files, personal data and sensitive logs private. Keep
credentials outside the workspace. Review publication rights by artifact.

Document country, dates, units, licence, source, keys and label generation
in `docs/data_dictionary.md`. Cite primary sources and record uncertainty.
Never invent metrics, prevented losses, regulatory obligations or compliance.

## Validation

Use only facts available at decision time. Test future events, missing
history, duplicate keys, schema changes and join cardinality. Split by
time with mature training labels. Fit transformations on training data.
Freeze thresholds before final evaluation. Report baselines, periods,
uncertainty, customer concentration and failed experiments. Obtain
independent review of consequential modelling choices. Withhold performance
claims when timing or sample size prevents credible validation.

## Development

Keep bronze, silver and gold in `dbt_project/models/`. Separate
`src/models/credit/` and `src/models/fraud/`. Keep rules and cases in
`src/serving/`, evaluations in `reports/` and limitations in `model_cards/`.
Use four spaces in Python and descriptive snake_case names. Pin versions
and record seeds. Name tests `tests/test_*.py` and functions `test_*`.

Run the archive audit privately with `python scripts/inspect_zindi.py`.
Once implemented, run from the root:

- `python -m pytest -q`
- `dbt build --project-dir dbt_project --profiles-dir dbt_project`
- `python -m uvicorn src.serving.api:app --reload`

Trace scoring through policy, case, deadline and human disposition.
Verify replay, retry safety and offline fallback.

## Risk Intelligence Copilot

Follow the final workflow in section 00 and controls in sections 05 and 11.
Use hosted DeepSeek Flash through LangChain. Reserve LangGraph for
investigations with human review. Avoid local language models. Start
regulatory RAG with PostgreSQL full-text search. Cite reviewed clauses
and abstain without evidence. Validate Pydantic outputs against source
facts. Keep tools read-only and scoring independent. Require human review
before sending notices.

Use synthetic hosted cases and cleared public excerpts only. Mock calls
in CI. The owner approved USD 2 total across Stage 3 DeepSeek development
and testing, including retries and evaluation. Enforce section 05 before
live use. No automatic reset or top-up. Log costs and fall back to templates.
Freeze 100 held-out questions. Stop before exceeding the cap and report
any unrun questions as pending.
Report live and mocked results separately.

## Contributions

Use short imperative commits. In pull requests link related issues,
summarize changes and checks, and report baseline and metric changes
with evaluation dates. Verify phase gates before advancing.
