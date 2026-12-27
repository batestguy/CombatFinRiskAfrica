# Local demo recovery

| Symptom | Immediate action | Evidence before resuming |
|---|---|---|
| Missing or malformed input | Stop the affected build. Preserve the last successful output separately. Check source columns, nulls, duplicate keys, date order and join counts. | Run the [credit contract checks](credit_build.md) in isolation or replay a fictional payment. Never substitute a future outcome. |
| Review request times out | Look up the existing receipt. Reuse the same key and payload only for a scoring retry. | Confirm one case and original reasons using the [payment guide](payment_review.md). Investigate conflicting payloads separately. |
| Assistant offline or rejected draft | Use the local template. Leave review decisions unchanged. Do not send a draft. | Compare the authorized replay to the brief and run the offline comparison. |
| Pending charge or missing ledger | Suspend paid work. Preserve the ledger. Match the request time, exact version, usage and tariff to provider billing. | Require verified reconciliation and current prices. Never initialize a replacement, clear a pending row or retry an uncertain request. |
| Amount alert | Verify units, date range and input version. Count pending outcomes separately. | Compare both versions on the [dated fixture](../reports/synthetic_monitoring.md). A persistent alert after rollback can indicate an input change. |
| Model mismatch | Leave the candidate inactive. Follow the [rollback rehearsal](synthetic_checks.md#rehearse-a-local-rollback) in the isolated training environment. | Require all 1,344 scores and all 140 selections to match the known fixture. Keep historical promotion blocked. |

For container startup or database health failures use the [Compose guide](compose_demo.md).
Stop with `make down`. Preserve volumes and never replace a missing reserved report.
