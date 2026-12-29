# Keep payment review local and credit scoring on hold

**27 December 2026 · Research decision**

Keep the amount rule as the fraud reference. Compare challengers at the
same arrival-time capacity and preserve reviewer discretion. A team with
fewer slots may prefer a different ranking. A daily cap alone cannot
guarantee a 30-minute case deadline.

| Evidence | What it supports | What remains open |
|---|---|---|
| Measured on Ugandan historical records | The [January comparison](xente_ranking.md) changes with capacity. The [arrival-time replay](xente_policy_v1.md) gives no consistent reason to replace amount. | Untouched later data, confirmation dates, customer concentration and actual review times. |
| Measured on July 2017 repeat loans | [Only 335 of 4,368](split_feasibility.md) could be due at the last application. All had the shortest term. | Dated outcomes covering longer terms. Nigerian origin remains inferred. |
| Simulated locally | Review, replay, [monitoring](synthetic_monitoring.md), [recovery](stage1_closeout.md) and [two shocks](stress_test_report.md) demonstrate the workflow. | Real impact, loss estimation, subgroup harm and applicable law. |
| Blocked | [Offline assistant checks](ai_evaluation.md) passed. No paid comparison is available. | Reconcile one uncertain charge. Keep the live pilot suspended. |

**Recommendation.** Show the fictional walkthrough. Keep historical findings
separate from the demo. Revisit a deployment decision only with dated labels,
authorized use, a fresh evaluation and independent fairness and legal review.
No measured savings, avoided losses or operational threshold follow from this work.

## 29 December 2026 addendum

- **International credit benchmark (separate from SuperLender):** Validated a forward-time pipeline on `1,347,681` US Lending Club loans (`CC BY 4.0`, untouched `2016–2018` test `n=518,334`): LightGBM AUC `0.6685` vs Logistic `0.6659` (`6.4×` D10/D1 spread). Does **not** transfer to Nigeria; SuperLender stays **ON HOLD**. See [credit_benchmark.md](credit_benchmark.md).
- **Live Copilot 6-topic probe:** Verified `deepseek-flash` under the `$2` cap (`$0.000692` actual, `$1.2602` total held). `3/6` matched verbatim and `3/6` were caught by the strict validator and safely reverted (`0/6` leaked). See [ai_evaluation.md](ai_evaluation.md).
- **Internal legal self-review & live sandbox:** Completed owner self-review for demo scope ([clause_review.md](../docs/clause_review.md) — not counsel), passed PostgreSQL 17 scoped clause check, and deployed the isolated free-tier backend on Render (`https://combatfinrisk-sandbox.onrender.com`) alongside GitHub Pages.
