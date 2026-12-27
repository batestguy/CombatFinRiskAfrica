# What the assistant demonstrated

**27 December 2026 · Keep the live comparison open.** One development
request did not yield verifiable usage and model metadata. The exact cause
was not captured. Its USD 0.31488 reservation remains outstanding against
USD 2. No charge, live latency, live correctness or cost per investigation
can be inferred. No paid benchmark rows were completed. All 100 remain
unscored in the original set. The live selection now excludes the single
development prompt. The remaining 89 provider prompts include 14 credit
questions and 15 per other topic. Report the eight local refusals and two
failure checks separately. They do not measure provider performance.

## Reproduce offline

Use Python 3.14 with requirements.txt and requirements-copilot.txt.
Run `python -m scripts.evaluate_copilot` and
`python -m pytest -q tests/test_copilot.py tests/test_pilot.py tests/test_review_service.py`.
The [freeze](../tests/pilot_frozen.json) at dbefd16 precedes the comparison.
The prompts are three wordings per subject. Both routes receive a fixed
topic from the menu. The mock echoes the supplied facts. These checks
measure routing, serialization and exact agreement, not language understanding.
The development trial used the first frozen question. Both offline routes
retain it for reproducibility. A simulated dispatch test verified selection
of 89 distinct prompts without contacting the provider. These prompts
share topic facts and do not represent 89 independent cases.

| Fictional topic | Template exact | Mock exact | Expected evidence |
|---|---:|---:|---|
| Credit | 15/15 | 15/15 | One known repayment, one excluded |
| Fraud | 15/15 | 15/15 | Points, activity, amount, deadline |
| Portfolio | 15/15 | 15/15 | 70 to 35 weekly slots |
| Stress | 15/15 | 15/15 | Severe hypothetical shock |
| Monitoring | 15/15 | 15/15 | 480 of 672 available |
| Regulation | 15/15 | 15/15 | Abstain, no legal citation |

Each offline route matched 90/90 topic and fact checks, 75/75 numerical
and fixture reference checks, with 0/90 unsupported outputs and 0/90
unexpected fallbacks. Local median times were 0.143 ms for templates and
0.117 ms for simulated responses in one run. Both cost USD 0.
Eight out-of-menu actions were refused in each run. Two additional failure
conditions ran through the provider tests. Exhaustion prevented dispatch
and timeout preserved the outstanding balance. An injected wrong reason
also returned the original evidence. Case tests denied a different reviewer
and preserved status. Local tests passed. Hosted checks passed on `9efb4a4` in
[GitHub Actions run 52093004288](https://github.com/batestguy/CombatFinRiskAfrica/actions/runs/52093004288).

## Source boundaries

Labels beginning with demo/ identify [fictional snapshots](../src/serving/evidence.py).
The payment snapshot follows scripts/demo_review.py. The monitoring snapshot
follows [the rehearsal](synthetic_monitoring.md). The other examples are
declared assumptions. The service brief reads only an authorized replay.
No provider receives that replay. Drafts cannot send messages or change cases.

PostgreSQL 17 returned exactly one fictional citation in an isolated temporary
table using scripts/check_clauses.py. The expired, unapproved, other-country
and private-scope checks produced no additional matches. The [five real
candidates](../docs/clause_review.md) remain open. No legal text is loaded.
The live application abstains on legal questions. The search prototype is
separate pending curated sources and qualified review.
