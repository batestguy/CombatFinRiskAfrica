# Stage 6 · Fictional fraud network assessment

**29 December 2026 · Public demonstration uses fictional data only.**

This report documents the decision-time shared-identifier network built in
`src/models/fraud/network_demo.py`. It uses **zero** private Xente or
SuperLender records.

## Why decision-time edges matter

A network graph built over a full historical window leaks future
relationships back into earlier payments. `build_decision_time_network`
enforces two strict invariants:

1. **Strict past only (`event_time_utc < cutoff_utc`).** Simultaneous and
   future events are excluded and listed in `excluded_event_ids`.
2. **No cross-study joins.** Mixing `xente` and `superlender` events raises
   `ValueError`. Ugandan payment records and inferred-Nigerian loan records
   are never linked.

## Fictional demonstration snapshot (14 Jan 2026 UTC)

At `10:00 UTC`, two distinct patterns are visible:

- **Concentrated shared-identifier cluster (`FR-1048`, `FR-1049`, `FR-1052`):**
  `CUST-A` shares device `DEV-901` with `CUST-B` (`NET-01`, `NET-02`) and
  payout account `ACC-44` with `CUST-C` (`NET-03`, `NET-04`).
- **Benign shared agent terminal (`AGT-KLA-04`):** Three unflagged customers
  (`CUST-D`, `CUST-E`, `CUST-F`) transact at the same mobile-money kiosk
  (`NET-05`, `NET-06`, `NET-07`). **Sharing an identifier alone does not
  establish fraud.**
- **Excluded at `10:00 UTC`:** `NET-09` (`10:04`), `NET-10` (`10:15`), and
  `NET-11` (`10:24`). Advancing the cutoff to `10:24 UTC` brings `NET-09` and
  `NET-10` into view while still excluding simultaneous `NET-11`.

## Private Xente boundary & limitations

The descriptive private link audit ([xente_links.md](xente_links.md)) remains
local and excluded from modelling because identifier meaning, permitted
operational use, and arrival timestamps remain unresolved. The completed
February reserve remains preserved privately and untouched. Any claim of
predictive graph lift would require permitted, timestamped links, fresh
untouched evaluation data, and independent review.

Reproduce the fictional network checks with:

```text
python -m pytest -q -p no:cacheprovider tests/test_fraud_network.py
```
