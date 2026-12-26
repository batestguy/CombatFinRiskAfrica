# Can we register a model?

**26 December 2026 · Historical registration remains blocked.** No historical model
is ready for registration under the current research plan. The subsequent
fictional rehearsal below provides software evidence only. See the
[Stage 1 closeout](stage1_closeout.md) for the final demo decision.

## Findings in order of impact

1. **Blocking · Xente payment fraud, Uganda.** The January 2019
   [development comparison](../model_cards/xente.md#L36-L53) supports
   exploratory ranking at a fixed review budget. Weekly refits and missing
   confirmation times prevent attributing changes to one model. No fresh
   [evaluation period](monitoring_feasibility.md#L29-L44) is available.
   Keep the completed February evaluation sealed. Before reconsidering,
   obtain approved new periods, dated confirmations and clearance rules.
   Freeze the model, preprocessing, observation window and review policy.
   Compare against absolute amount at equal capacity and report pending
   outcomes, customer concentration and uncertainty.
2. **Blocking · SuperLender repeat-loan lateness, likely Nigeria.**
   Only 335 of 4,368 loans were estimated due by the final application
   in July 2017. All 335 had 15-day terms. Estimated due dates cannot
   establish when outcomes became available. There is no fitted credit
   candidate. Keep the [training hold](../docs/credit_build.md#L26-L34)
   until longer approved histories provide actual outcome times and
   enough coverage across terms for separate mature training, calibration
   and evaluation periods. See the [timing audit](split_feasibility.md#L24-L52).
3. **High · Model identity in the fictional workflow.** The
   [tracker](../scripts/track_synthetic.py#L99-L109) saves summaries.
   [Monitoring](../scripts/monitor_synthetic.py#L28-L42) fits another
   logistic model. The shared workflow ID links two checks but cannot
   identify a fitted object for replay or recovery. A fresh independent
   review of both historical studies also found no eligible candidate.

## Stage 1 evidence

The scope follows sections 11 and 15 of the project plan. Registration,
permission to publish and approval for live use are separate decisions.

| Requirement | Status | Evidence and remaining work |
| --- | --- | --- |
| Refresh inputs and build features | Simulated | The [fixture and feature checks](../scripts/check_synthetic_training.py#L19-L85) regenerate fictional payments and check six features. No approved fresh historical batch is connected. |
| Train and evaluate | Simulated | The [combined workflow](../docs/synthetic_checks.md#run-training-and-monitoring-together) checks training and weekly ranking. Artificial flags follow the amount rule. Historical performance remains outside this workflow. |
| Record parameters, metrics and artifacts | Measured locally | Both summary hashes, parameters, metric sets, completed statuses and run links matched the local database. The training summary had 8 metrics and monitoring had 34. |
| Register an eligible version | Blocked for historical models | The local registry contained zero registered models and zero versions. A fictional version would need a saved pipeline and a verified reload. |
| Regenerate drift and outcome reports | Simulated | The [standalone rehearsal](synthetic_monitoring.md#how-to-reproduce) generates HTML and JSON. Tracking retains the aggregate summary. The paired weeks reuse payments and exclude 192 pending outcomes per week from quality measures. A fresh historical comparison remains blocked. |
| Identify an alerting version and restore a known fixture | Open | The injected amount shift was detected. Payment replay passed twice. Neither check exercises model restoration. |

The read-only check used the latest completed pair in the local tracking
store. Both source lists differed from the workspace only in the tracker.
Substituting the earlier search filter in memory reproduced both stored
file hashes. The lookup fix explains the difference. No historical data,
reserved results or fitted objects were opened. No new training was run.

## Original handoff proposal

Rehearse a **local fictional model handoff** using the logistic pipeline.
Save the fitted preprocessing and model together with feature order, seed,
package versions and training run ID. Reload in a fresh process without
refitting. Compare scores and selected payments against the original
fixture using a declared tolerance and exact review membership. Reject
missing or changed artifacts and incompatible inputs before scoring.

Once that passes, consider a fictional registry version and a recovery
exercise that traces the injected shift to that version and restores the
known fixture. Keep fitted objects private. Leave the historical evidence
gap visible even if the demonstration succeeds. Stage 2 packaging and
automation remain separate work.

## Follow-up on 26 December 2026

The [paired workflow](../docs/synthetic_checks.md#run-training-and-monitoring-together)
now passes the original fitted logistic model to monitoring. A fresh
process reproduced all 1,344 fictional scores with zero observed
absolute error. All daily ranks and 140 review selections matched.
This resolves the model identity finding for new paired runs only.
Standalone monitoring still fits its own model.

## Local recovery rehearsal

The [fictional registry exercise](../docs/synthetic_checks.md#rehearse-a-local-rollback)
switched from version 1 to version 2 and restored version 1. All 1,344
scores matched exactly after restoration, including the same daily order
and 140 review selections. The simulated amount alert was recorded
against version 2. Both versions showed the same normalized amount
distance of 1.742 because the input change was identical. Restoring
the model does not reverse that change. The initial registry counts
above describe the review before this exercise. The historical gaps
and restrictions remain in effect.
