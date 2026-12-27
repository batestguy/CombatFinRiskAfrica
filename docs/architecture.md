# What can cross each boundary?

[Open the full system diagram](system_architecture.html) in a local browser.
It separates the two private studies, fictional training, payment review,
assistant, optional hosted pilot and release checks.

```mermaid
flowchart LR
  P[Private archives] --> F[Timing and feature audits]
  F --> H[Local research reports]
  D[Fictional payment] --> A[Starlette authorization]
  A --> S[Scoring and policy]
  S --> C[(SQLite decision and case)]
  C --> R[Authorized replay]
  R --> B[Read-only case brief]
  T[Fictional training] --> M[(MLflow and PostgreSQL)]
  M --> W[Drift and recovery checks]
  Q[Fixed fictional menu] --> E[Offline evidence]
  E --> V[Fact and citation check]
  V --> U[Human review]
  Q -. explicit pilot only .-> L[(Budget ledger)]
  L -. reservation .-> X[Hosted Flash]
  X -. candidate .-> V
```

The service keeps one transaction boundary for scoring, retry and case
creation. It shares the existing role and case checks for status, replay
and `GET /case/{cid}/brief`. The brief uses a read transaction. It cannot
fetch private training files, change a case or dispatch a notice. Its
response is a draft. Only the separate case action route records a disposition.

The browser and Starlette service remain the local interface. A second web
framework would duplicate the authorization surface. The six-topic console
uses fictional snapshots. The optional LangGraph pause lives only for that
session and demonstrates reviewer matching. It is not an identity service.
No model libraries enter the payment image. The separate pilot only accepts
catalog indexes. No service request or user-entered case text is forwarded.

The PostgreSQL test uses a transient reviewed-clause table. A real store
needs an independent approval process, a read-only database role and trusted
scope assignment. Until then all regulatory answers abstain. No news job
runs. See [pilot evidence](../reports/ai_evaluation.md) and the
[recovery guide](runbook.md).
