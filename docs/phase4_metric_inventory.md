# Phase 4 metric inventory

This inventory maps every metric, chart, and table shown across the Phase 4
workspace (Stages 1–8) to its exact source artifact, calculation, period,
status, permitted audience, and verification example.

**Status labels used throughout Phase 4:**
- **Measured historical** — aggregated from genuine historical records under documented assumptions; no live claim.
- **Simulated fictional** — generated from labelled fictional fixtures or hypothetical scenario arithmetic for software demonstration only.
- **Blocked / on hold** — withheld because timing, billing reconciliation, or qualified review prerequisites are not met.

---

## 1. Payment review queue (Stage 1 & Stage 2)

| Metric / Chart | Business Question | Source & Command | Calculation & Denominator | Period & Timezone | Status | Audience | Verification Example |
|---|---|---|---|---|---|---|---|
| Open cases (`5`) | How many alerts need analyst attention? | `payment_review.html` (`reset()`) / live `GET /queue` | Count of `rows` where `state !== "closed"` | 14 Jan 2026, 10:24 UTC (paused demo clock) | Simulated fictional | Public portfolio | Initial offline load: 5 open (`FR-1048` claimed, `FR-1049..1052` waiting) |
| Trigger breakdown | Which rules routed payments into the queue? | `payment_review.html` (`rows[].decision.hits`) | Count of open cases carrying each hit (cases can carry more than one hit) | 14 Jan 2026, 10:24 UTC | Simulated fictional | Public portfolio | `SCORE_LIMIT`: 3 (`FR-1048`, `FR-1050`, `FR-1052`); `VELOCITY`: 2 (`FR-1048`, `FR-1049`); `LIST_MATCH`: 1 (`FR-1051`) |
| Demo SLA window | How long until each case is due? | `src/serving/review.py` (`WINDOW = 1800`) | Fixed 30 minutes (1,800 seconds) from case creation; demo setting only | UTC | Simulated fictional | Public portfolio | `FR-1048` created 09:58 UTC, due 10:28 UTC (4m left at 10:24 UTC) |
| Rule points & what-if | Which rule actually triggered review if threshold changes? | `src/serving/whatif.py` (`simulate_whatif`), `src/serving/review.py` (`evaluate`) | `40` pts for `abs(amount) >= 50,000 UGX`; `40` pts for `prior_count >= 3` in `[start - 1h, start)`. Independent triggers: `SCORE_LIMIT` (`score >= threshold`), `VELOCITY` (`prior_count >= 5`), `LIST_MATCH` (`listed=True`). **Not probabilities.** | UTC; copied inputs leave original untouched | Simulated fictional | Public portfolio | `FR-1048` (`125,000 UGX`, `5` prior): 80 pts; at threshold `81`, `SCORE_LIMIT` drops yet `VELOCITY` keeps `REVIEW`. `FR-1050` (`82,000 UGX`, `3` prior): at threshold `81`, becomes `NO_REVIEW`. |

---

## 2. Xente Uganda fraud ranking & arrival-time replay (Stage 1 & Stage 5)

| Metric / Chart | Business Question | Source & Command | Calculation & Denominator | Period & Timezone | Status | Audience | Verification Example |
|---|---|---|---|---|---|---|---|
| Development sample | How large is the January evaluation window? | `reports/xente_ranking.md`, `model_cards/xente.md` (`python scripts/xente_ranking.py` in Python 3.12 env) | Count of payment events, provider `FraudResult == 1` flags, customer-days, and distinct `CustomerId`s | 2–22 Jan 2019 UTC (Uganda) | Measured historical | Public portfolio (aggregates only) | `19,718` payments, `29` provider flags, `21` customer-days, `17` affected customers |
| Completed-day hits at 5 / 10 / 20 daily slots | Which method finds more flags at equal daily review capacity? | `reports/xente_ranking.md`, `model_cards/xente.md` | Direct flagged payments selected out of `29` total flags across 21 UTC days (invariant across 1, 7, 14-day assumed delays) | 2–22 Jan 2019 UTC | Measured historical | Public portfolio (aggregates only) | Activity: `0/0/0`; Amount: `17/23/29`; Logistic: `18/23/29`; Logistic w/o magnitude: `1/1/1`; LightGBM: `23/28/28` |
| 10-slot precision, recall, reviews/hit | What is the false-alert burden at 10 daily reviews? | `reports/xente_ranking.md` | Denominator: `210` reviews (`21` days × `10` slots) or `29` flags | 2–22 Jan 2019 UTC | Measured historical | Public portfolio | LightGBM: `28/210 = 13.3%` precision, `28/29 = 96.6%` recall, `182` false alerts, `7.5` reviews/hit. Amount: `23/29`, `9.1` reviews/hit. |
| Paired recall difference 95% CI | Is LightGBM's lead over Amount statistically clear? | `reports/xente_ranking.md` | 5,000 paired customer bootstrap draws of `17` affected customers (seed `42`, 7-day lag, 10 slots) | 2–22 Jan 2019 UTC | Measured historical | Public portfolio | LightGBM vs Amount (`+6 / −1` hits): `−3.4` to `+38.5` pp (includes `0`) |
| 1-review/customer/day cap | Does preventing repeat customer reviews change the ranking? | `reports/xente_ranking.md` | Direct hits out of `29` flags at `10` daily slots, `7`-day lag (customer-day coverage includes reviews of unflagged payments on a flagged day) | 2–22 Jan 2019 UTC | Measured historical | Public portfolio | LightGBM `20` hits (`20/21` customer-days) vs Amount `19` hits (`21/21` customer-days) |
| Arrival-time replay & stability | Does a learned cutoff beat Amount in arrival order? | `reports/xente_policy_v1.md`, `reports/stability_review.md` | `1,296` weekly policy scenarios (6 methods × 3 lags × 3 limits × 4 cost ratios × 2 units × 3 weeks) | 2–22 Jan 2019 UTC | Measured historical | Public portfolio (summary decision only; fine tables private) | Retain **amount** as reference; learned cutoffs fell each week while workload rose; no fixed cutoff supported |
| Operational fairness / burden | Who enters review most often? | `reports/operational_fairness.md` | Descriptive admissions and repeat reviews grouped by pre-week history | 2–22 Jan 2019 UTC | Measured historical | Public portfolio (directional summary only; group CSVs private) | Absent-history customers had higher review rate all 3 weeks; unflagged pooled direction reversed in week 3; fairness unresolved |
| February reserved evaluation | Is the final reserve open for tuning? | `docs/xente_protocol.md`, `reports/split_feasibility.md` | Completed once; never rerun or tuned | 6–12 Feb 2019 UTC | Blocked / private | **Local/Private excluded** (`reports/xente_reserved.csv`, `model_cards/xente_private.md`) | Preserved privately; never displayed in public demo |

---

## 3. Capacity & financial impact scenarios (Stage 3)

| Metric / Chart | Business Question | Source & Command | Calculation & Denominator | Period & Timezone | Status | Audience | Verification Example |
|---|---|---|---|---|---|---|---|
| Halving capacity exercise (`70 → 35` weekly slots) | What happens to known hits when weekly review slots halve? | `docs/release_review.md`, `scripts/compare_demo_capacity.py` | Completed-day ranking of `672` fictional payments/week (`48`-hour lag leaves 2 days pending) | 9–15 & 16–22 Jan 2019 UTC | Simulated fictional | Public portfolio | `10/day = 70` weekly reviews (`50` mature hits) vs `5/day = 35` weekly reviews (`25` mature hits). Halving removes `35` reviews (`25` mature, `10` pending); distinct from fraud losses. |
| Interactive scenario impact | How do review cost, detection, recovery, and burden move under editable assumptions? | `src/models/fraud/capacity_sim.py` (`python -m scripts.capacity_scenario`) | Closed-form arithmetic per week in UGX (explicitly labeled **scenario, not prevented losses**) | Hypothetical weekly horizon | Simulated fictional | Public portfolio | At `0` slots: `0` reviews, `0` cost, `0` recovery. At `0%` recovery: `0` illustrative recovery, negative net balance (assuming positive review or FP cost), break-even precision `fp_cost / fp_cost = 1.0` when `fp_cost > 0` else `None`. |

---

## 4. Synthetic monitoring & stress scenarios (Stage 5)

| Metric / Chart | Business Question | Source & Command | Calculation & Denominator | Period & Timezone | Status | Audience | Verification Example |
|---|---|---|---|---|---|---|---|
| Monitoring rehearsal & label lag | How does delayed outcome reporting affect weekly metrics? | `reports/synthetic_monitoring.md` (`scripts/monitor_synthetic.py`) | `672` fictional payments/week; flag = `amount > 7,500 UGX`; `48`-hour simulated availability | 9–15 & 16–22 Jan 2019 UTC | Simulated fictional | Public portfolio | `480/672` outcomes available (`192` pending, incl. `20/70` reviews/method). Jan 9–15: median `4,784.50 UGX`, `50/110` (`45.5%`). Jan 16–22 (doubled): median `9,569.00 UGX`, `50/288` (`17.4%`). |
| Evidently drift check | Was the injected amount shift detected? | `reports/synthetic_monitoring.md` (Evidently `0.7.15`) | Normalized Wasserstein distance vs illustrative `0.1` threshold | Jan 16–22 vs Jan 9–15 2019 UTC | Simulated fictional | Public portfolio | Amount drift `1.742`; model score drift `1.019` (both > `0.1`) |
| Hypothetical macro stress | How might downturn assumptions change NPL ratios? | `reports/stress_test_report.md` (`python -m scripts.stress_demo`) | Scenario rate minus baseline rate in percentage points (pp); **expected loss blocked** | Hypothetical 1-year | Simulated fictional | Public portfolio | Baseline `3.0%` GDP / `5.0%` NPL (`0.0`/`0.0` pp); Moderate `1.0%` / `7.0%` (`−2.0`/`+2.0` pp); Severe `−2.0%` / `10.0%` (`−5.0`/`+5.0` pp) |

---

## 5. SuperLender credit readiness (Stage 1 & Stage 5)

| Metric / Chart | Business Question | Source & Command | Calculation & Denominator | Period & Timezone | Status | Audience | Verification Example |
|---|---|---|---|---|---|---|---|
| Term coverage at final application | Could repayment outcomes have matured before training? | `reports/split_feasibility.md`, `src/models/credit/readiness.py` | Count of applications with proxy due date (`approval + term`) before final application | 1–30 Jul 2017 (timezone unspecified; Nigeria inferred) | Measured historical (**ON HOLD**) | Public portfolio (aggregates only) | `335` of `4,368` estimated due (`125` late, `210` on time): 15d `335/919`, 30d `0/3,129`, 60d `0/288`, 90d `0/32` |
| History masking & missingness | How many future timestamps were masked at application? | `reports/split_feasibility.md` | Matched history audit (`18,183` rows) | Jul 2017 | Measured historical (**ON HOLD**) | Public portfolio | `756` closure & `664` first-payment timestamps masked (may overlap); `9` applicants lacked history |
| Readiness gate status | Can a credit model be trained or scored? | `src/models/credit/readiness.py`, `reports/credit_readiness_decision.md` | 7 mandatory gates (timezone, outcome dates, multi-term maturity, 3 sequential periods, default definition, leakage audit, authorization/geography) | Evaluated 29 Dec 2026 | **Blocked / on hold** | Public portfolio | `HOLD` — fails timezone, observed outcome date, multi-term maturity, sequential periods, default vs lateness, and verified geography |

---

## 6. Fraud network demonstration (Stage 6)

| Metric / Chart | Business Question | Source & Command | Calculation & Denominator | Period & Timezone | Status | Audience | Verification Example |
|---|---|---|---|---|---|---|---|
| Fictional decision-time network | Which shared-identifier relationships are known *before* cutoff? | `src/models/fraud/network_demo.py`, `reports/fraud_network_assessment.md` | Edges linking two distinct customers on a shared identifier from events strictly `< cutoff_utc`; zero cross-study joins | 14 Jan 2026 UTC (fictional) | Simulated fictional | Public portfolio | `DEV-901` / `ACC-44` cluster around `FR-1048` vs benign shared agent terminal `AGT-KLA-04` (unflagged customers); future/simultaneous events excluded |
| Private Xente link audit | Are shared identifiers predictive in real Xente data? | `reports/xente_links.md`, `docs/data_dictionary.md` (`python -m scripts.xente_links`) | Excluded from modelling pending identifier meaning, permission, and arrival time | Archive Nov 2018 – Feb 2019 UTC; dev audit `< 23 Jan 2019 UTC` | Blocked / descriptive only | **Local/Private excluded** (`data/private/xente_links.html`) | Incremental value untested; never joined with SuperLender |

---

## 7. Copilot evaluation & regulatory clauses (Stage 4)

| Metric / Chart | Business Question | Source & Command | Calculation & Denominator | Period & Timezone | Status | Audience | Verification Example |
|---|---|---|---|---|---|---|---|
| Offline template & mock checks | Do routing, schema, fact checks, and refusals work without a provider? | `reports/ai_evaluation.md` (`python -m scripts.evaluate_copilot`) | Exact match vs `tests/pilot_frozen.json` (`100` items: `90` topic, `8` refusals, `2` failure checks) | 27 Dec 2026 | Simulated fictional / measured offline | Public portfolio | Template: `90/90` exact (`15/15` × 6), `0.143 ms` median, `$0`. Mock: `90/90` exact, `0.117 ms` median, `$0`. Refusals: `8/8`. |
| Paid DeepSeek pilot | How does the hosted model perform? | `reports/ai_evaluation.md`, `docs/copilot_handoff.md` | Cumulative `USD 2.00` cap in local SQLite ledger (never reset) | 29 Dec 2026 off-peak (`deepseek-flash`) | Measured live | Public portfolio (aggregates only; ledger stays local) | `8` verified settled calls (`USD 0.000692184` actual; `USD 1.260212184` total held incl. 4 prior/timeout holds; `USD 0.739787816` left). 6-topic probe: `3/6` exact (`credit`, `stress`, `regulation` abstention), `3/6` caught & reverted (`fraud`, `portfolio`, `monitoring`), `0/6` leaked. |
| Lending Club credit benchmark | How does a full forward-time credit model perform on dated loans? | `reports/credit_benchmark.md`, `model_cards/credit_benchmark.md` (`scripts/credit_benchmark.py` in Py 3.12) | Train `≤ 2014` (`453,804`), Platt cal `2015` (`375,543`), Test `2016–2018` (`518,334`, `116,187` defaults) | US loans 2007–2018 (`CC BY 4.0`, DOI `10.5281/zenodo.11295916`) | Measured historical (intl benchmark) | Public portfolio (aggregates only; CSV gitignored) | Logistic AUC `0.66588` / PR-AUC `0.34953` / KS `0.23574` / Brier `0.16512`; LightGBM AUC `0.66849` / PR-AUC `0.35448` / KS `0.24067` / Brier `0.16451`; D1 `6.66%` vs D10 `42.66%`. |
| Regulatory clauses | Can the assistant answer legal/compliance questions? | `docs/clause_review.md`, `docs/clause_register.csv` | Qualified review approval required per clause | As of 29 Dec 2026 | **Blocked / abstaining** | Public portfolio | `0` approved real clauses; `5` open candidates (`NG01–NG04`, `UG01`). PostgreSQL 17 temporary test matched `1` fictional clause only. |
