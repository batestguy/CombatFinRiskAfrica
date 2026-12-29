# What the assistant demonstrated

**29 December 2026 · Live DeepSeek Flash verification complete (6-topic probe + dev/eval credit calls).**
Under owner direction to run live tests while preserving the cumulative USD 2.00 cap
and never resetting the ledger, we resolved the version-string mismatch (`deepseek-flash`
returned instead of `DeepSeek-V4.1-Flash-1214`), bumped HTTP timeouts to 45s/60s, and ran
live calls across all six topics.

| Live metric (29 Dec 2026 off-peak) | Result |
|---|---|
| Total verified settled live calls | **8** (`2` earlier credit checks + `6`-topic probe) |
| 6-topic probe exact verbatim matches | **3/6** (`credit`, `stress`, `regulation` abstention) |
| 6-topic probe caught by validator & reverted | **3/6** (`fraud`, `portfolio`, `monitoring` — `unsupported draft`) |
| Unsupported outputs leaked to user | **0/6** (strict Pydantic + exact-fact gate protected every call) |
| All 8 verified calls exact / fallback / leaked | **5/8** exact · **3/8** safe fallback · **0/8** leaked |
| Actual spend on 8 verified live calls | **USD 0.000692184** (< 0.1 cent total) |
| Total ledger held (incl. 4 retained `$0.31488` prior/timeout holds) | **USD 1.260212184** (`USD 0.739787816` remaining of USD 2.00 cap) |
| Observed live latency (6-topic probe) | `5.4–26.4 s` (median `9.7 s`) |
| Remaining unscored eval prompts | `82` of `89` (kept pending to preserve budget margin) |

These live findings validate the core architectural thesis: **a live language model
can occasionally paraphrase or alter supplied facts, so strict schema and exact-fact
verification plus verified offline fallback remain mandatory.**

Keep offline, mocked, and live results strictly separate below.

---

## Earlier offline & mocked evaluation (27 December 2026)

**Prior note (superseded for live status by 29 Dec 2026 section above):** One earlier
development request did not yield verifiable usage metadata. Its USD 0.31488 reservation
remains conservatively counted in the ledger total above.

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
