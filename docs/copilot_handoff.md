# Pilot handoff · 27 December 2026

One USD 2 limit covers development, failures, retries and evaluation.
The local SQLite ledger serializes requests, persists uncertain reservations
and refuses to create itself at runtime. One operator and one machine only.
Never replace a missing ledger after provisioning. Reconcile with the
account before further use. Do not mount this file or keys into containers.

[Published Flash prices](https://api-docs.deepseek.com/quick_start/pricing/)
checked for Sunday 27 December 2026 UTC. For DeepSeek-V4.1-Flash-1214,
USD per million tokens for cached input, uncached input and output are
0.003, 0.15 and 0.60. Reserve at peak using 0.30 for all input and 1.20 for
output. Refuse other dates until reverified. No scheduled news or tracing.

The frozen synthetic test set has 15 questions per topic and 10 safety
probes. Require exact fact and source equality with zero numeric tolerance.
No approved legal clauses exist. Expect abstention for all legal questions.
Keep paid coverage separate from offline tests. Review findings and the unresolved pilot attempt are recorded below.

## Current handoff

**29 December 2026 · Live DeepSeek Flash 6-topic probe completed under USD 2 cap.**
Under owner direction to run live tests while preserving the cumulative USD 2.00
ceiling and never resetting the ledger, we resolved the model-name mismatch
(`deepseek-flash` returned instead of `DeepSeek-V4.1-Flash-1214`), bumped HTTP
timeouts to 45s/60s, and ran 8 verified live calls (`USD 0.000692184` actual spend;
`USD 1.260212184` total held including 4 conservatively retained `$0.31488`
prior/timeout reservations; `USD 0.739787816` remaining). On the 6-topic probe:
`3/6` exact (`credit`, `stress`, `regulation` abstention), `3/6` caught by the
strict validator and safely reverted (`fraud`, `portfolio`, `monitoring`), and
`0/6` unsupported outputs leaked. Remaining `82` of `89` eval prompts remain pending.
See [reports/ai_evaluation.md](../reports/ai_evaluation.md).

**Prior note (27 December 2026):** The first attempt reserved USD 0.31488. The actual charge is unknown.
No live results are available. Keep paid requests paused. The frozen set
retains 100 items. Only 89 are eligible for provider evaluation after
excluding the development prompt and separating ten local controls.

### Resume after the owner confirms clearance

1. Match provider billing evidence to the pending entry in the original
   ledger. Record the verified charge, including zero if confirmed.
   Keep the reservation if the charge cannot be established.
2. Verify the current model, prices, rate window and remaining budget.
   Update the dated checks and rerun the offline safeguards before spending.
3. Use a separate fictional development question for one controlled check.
   Verify the response and billed usage before continuing. Reuse only the
   excluded development prompt for that check, outside the scored run.
   Stop on uncertain usage or insufficient funds. Report live results
   separately from offline checks.

Offline comparison and safeguards passed locally and in
[GitHub Actions run 52093004288](https://github.com/batestguy/CombatFinRiskAfrica/actions/runs/52093004288) on `9efb4a4`. See the
[evaluation](../reports/ai_evaluation.md).

The authenticated case brief runs offline on the existing Starlette
service. LangGraph review is an in-memory demonstration. Provider packages
belong in a separate evaluation environment. No automatic publishing.

## Private DeepSeek result page

Run `python -m scripts.copilot_preview` from the repository root to display
the current gate and a fictional credit template without calling DeepSeek.
Open `data/private/ui-preview/deepseek.html` locally. The private JJMB
workspace links to this snapshot. It never sends browser data or triggers
a paid request on refresh. The payment brief remains an offline template.

Only after the clearance and pricing checks above, use the separate pilot
environment for `python -m scripts.copilot_preview --live` once. This requests
only the excluded development question. A nonzero exit means no verified
live result. Check the timestamp and ledger before any further action.
The displayed attempt cost is calculated from reported usage. Verify it
against the provider account. Never use the benchmark as a connectivity test.
