# What can cross each boundary?

[Open the full system diagram](system_architecture.html) in a local browser.
It separates the private studies, the Lending Club international benchmark,
fictional training, the payment review service, the per-visitor Render free-tier
sandbox, the verified assistant evaluation, and release checks.

```mermaid
flowchart LR
  P[Private archives] --> F[Timing and 7-gate readiness audits]
  F --> H[Local research reports - SuperLender ON HOLD]
  LC[Lending Club CC BY 4.0 US] --> CB[Train <=2014 / Cal 2015 / Test 2016-2018]
  CB --> BR[Aggregate benchmark report - non-transferable]
  D[Fictional payments FR-1048..1052] --> A[Starlette API + SandboxManager]
  A --> S[Rules, Policy & What-If Copy]
  S --> C[(Isolated SQLite DB - 30m TTL)]
  C --> R[Authorized replay & /health /docs]
  R --> B[Read-only case brief & trace]
  T[Fictional training] --> M[(MLflow and PostgreSQL)]
  M --> W[Drift, capacity 70->35 & rollback]
  N[Fictional network events] --> NG[Strict past-only edges & benign kiosk]
  Q[Fixed 6-topic menu] --> E[Offline templates 90/90]
  Q -. opt-in capped pilot .-> L[(SQLite USD 2 ledger)]
  L -. deepseek-flash .-> X[Live 6-topic probe: 3/6 exact]
  X --> V[Strict schema & exact-fact gate]
  E --> V
  V --> U[Human review - 0/6 leaked]
```

## Live public deployments (`$0/month`)

- **Static offline fallback (GitHub Pages):** `https://batestguy.github.io/CombatFinRiskAfrica/` — zero external network calls, 6-tab Phase 4 workspace, rotating themes, embedded JJMB Data Science logo.
- **Interactive isolated backend (Render Free Tier, Frankfurt):** `https://combatfinrisk-sandbox.onrender.com` — `src/serving/sandbox.py` provisions one ephemeral SQLite database and fresh Bearer role tokens per visitor (`30`-minute idle TTL, `64`-session cap, one-click reset).

## Key boundaries

- **Single transaction boundary** for scoring, retry safety, and case creation; `GET /case/{cid}/brief` is strictly read-only.
- **No cross-study joins:** Ugandan Xente payment records, held Nigerian-inferred SuperLender loans, and US Lending Club benchmark loans remain permanently separate.
- **Verified live AI guardrails:** On the 29 December 2026 live probe (`deepseek-flash`), strict validation caught 3 of 6 altered drafts (`fraud`, `portfolio`, `monitoring`) and safely reverted them to verified snapshots (`0/6` leaked; `82/89` reworded prompts remain pending under the cumulative `USD 2` cap).
- **Legal clause search:** Owner internal self-review completed for demo scope ([clause_review.md](clause_review.md) — not formal legal advice). Disposable PostgreSQL 17 scoped clause test passed; live assistant continues abstaining until qualified counsel clears real text.
