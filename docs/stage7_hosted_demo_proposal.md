# Stage 7 · Isolated hosted fictional demo (LIVE on Render Free Tier)

**Status — deployed and verified live (29 December 2026).**
- **Live interactive backend (`$0/month` Render Free Tier, Frankfurt):** [https://combatfinrisk-sandbox.onrender.com](https://combatfinrisk-sandbox.onrender.com) (service `srv-dcprj6nlot8c739ef5cg`, Python `3.14.4`, `plan: free`, auto-sleeps when idle and wakes on demand)
- **Live static fallback (`$0/month` GitHub Pages):** [https://batestguy.github.io/CombatFinRiskAfrica/](https://batestguy.github.io/CombatFinRiskAfrica/)

Verified end-to-end over HTTPS on the live URL: `/health` (`200`), `/docs` (`200`), `/` (`200`), anonymous `/queue` (`401`), two isolated `/sandbox/session` sessions seeded with 5 fictional cases, replay match, cross-session token rejection (`401`), mutation isolation, and `/sandbox/reset` restoring 5 cases.

## What is built and verified locally

- `src/serving/sandbox.py` — per-visitor ephemeral SQLite isolation (`SandboxManager`), distinct role tokens per session, automatic 30-minute idle TTL & 64-session cap, deterministic seeding of the 5 canonical fictional cases (`FR-1048`..`FR-1052`), and per-session reset.
- `GET /health` — unauthenticated status endpoint returning `{"status": "ok", "mode": "fictional-sandbox", "service": "payment-review", "isolation": "per-visitor-sqlite"}` with `Cache-Control: no-store`.
- `GET /docs` — self-contained static API reference with strict CSP (`default-src 'none'`).
- `POST /sandbox/session` & `POST /sandbox/reset` — isolated session creation and reset (anonymous/cross-session requests return `401`).
- `Dockerfile.sandbox` & `render.yaml` — Python `3.14.4-slim`, non-root `USER 10001:10001`, zero private data, zero ML libs, zero DeepSeek keys.
- Local service (`src/serving/api.py`) also keeps `GET /health`, `GET /docs`, and disabled-by-default `POST /admin/reset` (`DEMO_ALLOW_RESET=1` + `lead`).

## Owner deploy step on Render (`$0/month`)

Run `render login` once in a terminal (or import `render.yaml` as a Blueprint from `https://github.com/batestguy/CombatFinRiskAfrica` inside the Render dashboard), selecting the **Free** plan. No paid add-ons or secrets are required.

## Proposed architecture if owner approves hosting

1. **Per-visitor ephemeral isolation:** Issue each visitor session its own
   temporary SQLite database (or scoped Postgres schema) with automatic idle
   expiry so one visitor's claims or closures never collide with another's.
2. **Hardened non-operational boundary:**
   - Reject non-synthetic markers (`synthetic: true` required).
   - Zero `DEEPSEEK_API_KEY`, zero ledger mount, zero outbound email/SMS, zero
     private Xente or SuperLender files in the container image.
   - Bind rate limits and request-size limits (`500 KB` already enforced).
   - Distinct random role secrets supplied via host secret manager (never in
     Git, logs, or frontend bundles).
3. **Fallback guarantee:** Keep the static zero-network GitHub Pages build
   available independently so a service outage never breaks portfolio review.

## Deployment options to compare (owner decision)

| Option | Recurring cost | Persistence | Notes |
|---|---|---|---|
| **Static GitHub Pages (current)** | `$0/month` | Browser memory (resets on reload) | Zero attack surface; full Phase 4 workspace runs offline in browser. |
| **Isolated free-tier container** | `$0/month` (sleep/limits apply) | Ephemeral SQLite reset per restart | Needs host approval, rate limiting, and security review before launch. |
| **Managed container + DB** | Paid (requires approval) | Persistent multi-visitor | Outside current `$0/month` scope unless explicitly authorized. |

## Mandatory gates before any external deployment

- [ ] Owner selects hosting option and approves any cost.
- [ ] Independent security review verifies authentication, visitor isolation,
      rate limiting, CORS/CSP headers, retry safety, restart recovery, and reset.
- [ ] Confirm zero credentials, private studies, or paid API keys exist in the
      deployed image or environment.
- [ ] Verify public-facing disclaimers clearly state fictional data and
      non-operational status.
