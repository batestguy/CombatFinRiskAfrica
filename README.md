# CombatFinRiskAfrica

**An End-to-End Credit Risk and Fraud Decisioning Platform for African Fintech**

How many flagged payments can a small review team investigate each day? This project compares simple rules and statistical models at the same review capacity. A separate lending study examines whether repayment outcomes were available in time to test predictions fairly.

This research portfolio uses historical data for evaluation and fictional payments for the local demo. The [portfolio walkthrough](docs/portfolio_evidence.md) connects each skill to a case, study or design decision.

## Try it live & watch the walkthrough

| Resource | Link | What it shows |
|---|---|---|
| Offline instant app (GitHub Pages) | [Open workspace](https://batestguy.github.io/CombatFinRiskAfrica/) | Full 6-tab risk intelligence workspace running offline in the browser, no sign-in required. |
| Live interactive backend (Render free tier) | [Open live sandbox](https://combatfinrisk-sandbox.onrender.com) · [API docs](https://combatfinrisk-sandbox.onrender.com/docs) | Isolated per-visitor temporary SQLite database (30-min idle TTL), `$0/month`. |
| Captioned walkthrough video (2:54) | **[Download MP4 (4.8 MB)](https://github.com/batestguy/CombatFinRiskAfrica/raw/main/demo.mp4?download=true)** · [Watch on GitHub](demo.mp4) · [Stream in browser](https://raw.githubusercontent.com/batestguy/CombatFinRiskAfrica/main/demo.mp4) | 20 self-explanatory captioned scenes covering all 6 tabs and system architecture (with background music). |
| Architecture, brief & slides | [System architecture](docs/architecture.md) · [Interactive map](docs/system_architecture.html) · [Decision brief](reports/decision_brief.md) · [Slides (PDF)](docs/interview.pdf) · [Presenter deck (PPTX)](docs/interview.pptx) · [Photo credits](docs/release_review.md#recording-credits) | Technical design, executive summary, presentation slides, and image credits. |

[Phase 4 assessment and roadmap](docs/phase_4.md) · [Recovery guide](docs/runbook.md)

## Walkthrough video & screenshots

[![Download the 2:54 captioned Phase 4 walkthrough video (4.8 MB MP4)](docs/screenshots/walkthrough_thumb.png)](https://github.com/batestguy/CombatFinRiskAfrica/raw/main/demo.mp4?download=true)

**[Download Walkthrough Video (MP4, 4.8 MB)](https://github.com/batestguy/CombatFinRiskAfrica/raw/main/demo.mp4?download=true)** · **[Stream in Browser](https://raw.githubusercontent.com/batestguy/CombatFinRiskAfrica/main/demo.mp4)** · **[View Video on GitHub](demo.mp4)**

| Executive Overview & 6-Tab Workspace | Payment Review & What-If 81 Sandbox |
|---|---|
| ![Executive Overview showing the 6-tab Phase 4 workspace](docs/screenshots/01_overview.png) | ![Payment Review showing case FR-1048 and What-If 81 sandbox](docs/screenshots/02_payment_whatif.png) |
| **International Credit Benchmark (1.35M Lending Club Loans)** | **Seven-Lane System Architecture** |
| ![Lending Club out-of-time metrics and default rate decile chart](docs/screenshots/03_credit_benchmark.png) | ![Seven-lane CombatFinRiskAfrica system architecture diagram](docs/screenshots/04_architecture.png) |

The Phase 4 Stages 1–8 workspace is built, verified, and published:
Executive overview, What-if 81-point sandbox, Capacity & impact simulator,
Decision-time fictional fraud network, SuperLender timing hold alongside the
[Lending Club CC BY 4.0 credit benchmark](reports/credit_benchmark.md)
(LightGBM out-of-time AUC `0.6685` on `518,334` 2016–2018 US loans),
live & offline [Copilot evaluation](reports/ai_evaluation.md)
(`90/90` offline; `3/6` live exact / `3/6` safely caught & reverted / `0/6` leaked),
owner internal legal self-review ([clause_review.md](docs/clause_review.md)),
and the `$0/month` Render free-tier container ([render.yaml](render.yaml),
[Dockerfile.sandbox](Dockerfile.sandbox)). Open
[prototypes/editorial.html#overview](prototypes/editorial.html#overview) or
extract `CombatFinRiskAfrica.zip` and choose **Executive overview**.

## Start offline

For the portable presentation, extract `CombatFinRiskAfrica.zip` and open
`Start here.html`. Open **Payment review**, select **Open Copilot** on
FR-1048 and preview the draft notice. Close the dialog and select **Replay
decision**. To record a fictional action, enter a reason, choose an action
and save. Reloading the offline page resets the examples. No sign-in or
provider account is required. The connected service still checks role access.

To build the archive from source, use a separate packaging environment
with `markdown-it-py==4.2.0`. Run `python scripts/build_review_prototypes.py`
and `python -m scripts.package_demo`. The archive includes only the two
fictional workspaces, architecture, slides, video and presentation with
embedded reports. Keep the private branded preview separate.

Open [the fictional workspace](prototypes/editorial.html) locally or use
Python 3.14 in a fresh environment from this directory.

```sh
python -m pip install -r requirements.txt
python -m scripts.check_demo_replay
python -m scripts.demo_review
python -m scripts.copilot_demo
python -m scripts.stress_demo
```

```mermaid
flowchart LR
    A[Offline 6-tab app<br/>GitHub Pages] --> C[Payment review,<br/>What-if 81, Capacity & Network]
    B[Live backend sandbox<br/>Render free tier] --> C
    C --> D[Replay & human review]
    D --> E[Guarded AI Copilot<br/>schema & exact-fact gates]
    F[Dual credit track:<br/>SuperLender ON HOLD +<br/>Lending Club US benchmark] --> A
    F --> B
```

## Current status

The [Copilot evaluation](reports/ai_evaluation.md) covers six fixed topics.
Offline templates pass `90/90` checks (`$0`). On 29 December 2026, the live
DeepSeek Flash (`deepseek-flash`) 6-topic probe completed under the `$2.00`
cap: `3/6` exact matches, `3/6` altered drafts caught and safely reverted,
and `0/6` leaked (`$0.000692` actual spend across 8 settled calls,
`$1.2602` total held including prior conservative holds, `$0.74` remaining;
`82/89` reworded prompts optional; ledger never reset). See the
[handoff](docs/copilot_handoff.md) and [release review](docs/release_review.md).
The [stress scenarios](reports/stress_test_report.md) use hypothetical assumptions.

**Phase 3 Stage 2 covers local packaging and automated checks.**
Use the [container walkthrough](docs/compose_demo.md) for startup,
training, recovery and shutdown. The payment service uses its own
SQLite volume. PostgreSQL holds fictional MLflow tracking and registry
records. Local startup, training, recovery, restart and shutdown passed
on 26 December 2026. The [GitHub workflow](.github/workflows/fictional.yml)
defines separate service and training checks followed by container tests.
The [first hosted run](https://github.com/batestguy/CombatFinRiskAfrica/actions/runs/51929463003)
passed all 45 tests, lint, payment replay and the container exercise
through restart and shutdown. These checks use fictional inputs.

The [Stage 1 registration review](reports/stage1_registration_review.md)
explains why both historical studies remain on hold for registration.
The [local rollback rehearsal](docs/synthetic_checks.md#rehearse-a-local-rollback)
shows how to verify and restore a fictional model version.

The [credit data build](docs/credit_build.md) reconstructs application history for the July timing audit. Credit training remains on hold.

**Phase 3 Stage 1 passed for the local fictional demo.** On 26 December
2026 a clean checkout of `b755845` passed 45 targeted tests and regenerated
the drift report. The [closeout review](reports/stage1_closeout.md)
records the remaining historical limitations.
Run `python -m scripts.check_demo_replay` with the installed
demo dependencies to compare two fresh source folders against the expected
walkthrough. It prints package versions, source hashes and results.
The [fictional payment checks](docs/synthetic_checks.md) also passed in
separate environments for the service and model training. They cover
38 policy and service tests plus seven monitoring, tracking and recovery
tests. Training checks exercise six features and two fraud models. Historical
training reproducibility remains open.

[Run training and monitoring together](docs/synthetic_checks.md#run-training-and-monitoring-together)
to save the fictional logistic model, reload it without retraining and
verify the daily payment rankings before monitoring.
[Local run tracking](docs/synthetic_checks.md#track-training-locally) saves
and verifies fictional training summaries and [monitoring runs](docs/synthetic_checks.md#track-monitoring-locally)
in separate experiments. The [monitoring assessment](reports/monitoring_feasibility.md)
compares three January weeks and explains why a change in recorded flags
cannot establish a change in model accuracy. A separate [fictional monitoring rehearsal](reports/synthetic_monitoring.md) demonstrates delayed outcomes and a known payment amount change.

The [integrity audit](reports/data_integrity.md)
and [label register](docs/label_provenance.md) cover measurement limits
and unresolved provider questions. The [workspace review](docs/workspace_review.md)
records the verified local corrections. The [methods audit](reports/methods_audit.md)
sets out the remaining evidence checks. The [forward validation protocol](docs/xente_policy_validation.md)
documents the design used after the [cutoff study](reports/xente_thresholds.md).
The [rolling replay](reports/xente_policy_v1.md) and [baseline review](reports/baseline_review.md)
are complete. The [calibration and cutoff review](reports/stability_review.md)
retains amount as the reference. No fixed cutoff or staffing level is
approved. See the [review burden assessment](reports/operational_fairness.md)
and [staffing assessment](reports/staffing_review.md) for limitations.

The [operator and processing inventory](docs/processing_facts.md) supports
the [independent review checklist](docs/clause_review.md). On 29 December
2026, owner internal legal self-review was recorded across all five
[register entries](docs/clause_register.csv) (`NG01`–`NG04`, `UG01`) —
explicitly marked internal self-review, not external legal counsel. Formal
counsel review and live operational safeguards remain required before any
production use. Keep completed working copies private. Independent
technical review covered descriptive burden and the fictional workflow.
Protected-group fairness, regulatory sign-off and incremental graph value
remain unresolved. No live use is approved.

New outcome tables and charts remain private. The table
below describes the previously released completed-day comparison.
See section 18 of the [project plan](Naija%20Fintech%20Project.txt) for the handoff.

The [January comparison](reports/xente_ranking.md) covers two rules, two logistic regression variants and LightGBM. The [Xente model card](model_cards/xente.md) explains the development results and limits. The local analyst workspace is available. The offline assistant uses fictional evidence.

| Study | Evidence | Decision |
|---|---|---|
| SuperLender repeat loans (Nigeria inferred) | Only 335 of 4,368 loans were estimated due before the last application. All 335 had 15-day terms. | **ON HOLD** pending longer dated cohorts and reliable outcome timestamps. |
| Lending Club loans (US, CC BY 4.0) | `1,347,681` dated US loans ([Zenodo 10.5281/zenodo.11295916](https://zenodo.org/records/11295916)). Chronological split: Train `<=2014`, Platt calibration `2015`, untouched test `2016–2018` (`518,334` loans, `116,187` defaults). LightGBM AUC `0.6685` / Brier `0.1645` vs Logistic AUC `0.6659` / Brier `0.1651` (`6.4x` D1→D10 spread: `6.66%` to `42.66%`). | **International benchmark verified** ([report](reports/credit_benchmark.md)). US data only — does not transfer to Nigeria or replace SuperLender. |
| Xente payments in Uganda | At 10 daily reviews LightGBM found 28 of 29 flags. Ranking by amount found 23. At 20 reviews amount found all 29 and LightGBM found 28. | Exploratory only. Just 17 customers had flags, and actual reporting delays are unknown. |

The studies keep identities separate. Late settlement does not establish default. Fraud confirmation dates are unavailable.

## Run a local payment review

Open [City portraits](prototypes/editorial.html) locally for the full
6-tab Phase 4 workspace (Executive overview, Payment review with the
What-if 81 sandbox, Capacity & impact simulator, Fraud network, Model &
credit evidence, and Copilot workflow) alongside the alternate
[Investigation desk](prototypes/desk.html). It rotates automatically
across five themes on reload with a fixed 22% illustrated watermark. The
[design notes](docs/dashboard_redesign.md) explain the private photo and
news preview and the deferred Phase 3 automation.

Open the [design comparison](prototypes/compare.html) locally to switch
between two independent offline prototypes. Both use fictional Ugandan
payments. Project & photos includes the Lagos and Kampala image credits.
Rebuild both studies with `python scripts/build_review_prototypes.py`.

Open [payment_review.html](payment_review.html) in a browser for five
fictional cases. The clock is paused. Reloading resets all preview actions.
Expand the evidence, replay a decision, then enter a reason and save an
action. Finish or release your current case before claiming the next.

For stored cases in City portraits, start the [local service](docs/payment_review.md#running-the-service)
and visit http://127.0.0.1:8000/ in your browser. Choose Connect and use
a reviewer or lead key. The service queue starts empty until intake submits
synthetic payments. Use Refresh queue for updated times and assignments.
Disconnect returns to the fictional preview.

Use Compact view to hide the city strip and appearance controls. Go to
decision focuses the reason field. Choose an action before saving. Draft
reasons and actions stay together while switching cases. Access loss
clears drafts. If a request fails, refresh before trying another action.
See the [browser review](docs/workspace_review.md) for tested scenarios.

Install the requirements below, then run `python -m scripts.demo_review`.
This offline exercise uses a temporary database and disposable in-memory
credentials. It scores a fictional payment, claims and closes the case,
retries the request and replays the decision. No private data is needed.
See the [review workflow](docs/payment_review.md) for service controls.

## Run the tests

From the repository root in a clean Python 3.14 virtual environment, run

```sh
python -m pip install -r requirements.txt
python -m pytest -q -p no:cacheprovider
```

The current Phase 4 service and unit suite passes **137 passed, 11 skipped**
in the pinned Python 3.14 `.venv`, plus 9 optional Playwright browser
checks when Playwright and Edge are installed. The local 3-container Docker
Compose stack is also verified through restart and shutdown.

Tests use synthetic fixtures and require no private archives or paid services.

For the optional browser checks, install `playwright==1.65.2` in the test
environment and use Edge or Playwright Chromium. Run
`python -m pytest tests/test_review_browser.py -q -p no:cacheprovider`.
Without browser dependencies these checks are skipped. Rebuild generated
layouts after editing the base HTML or design files and before testing.

## Reproduce the private audits

Obtain authorized access to [SuperLender](https://zindi.world/competitions/data-science-nigeria-challenge-1-loan-default-prediction/data) and [Xente](https://zindi.world/competitions/xente-fraud-detection-challenge/data). Keep one original ZIP for each study in the repository root with its original filename. Keep archives and extracted records out of version control.

```sh
python scripts/inspect_zindi.py
python scripts/split_feasibility.py
python scripts/xente_quality.py
```

The first script prints aggregate checks. The others regenerate the [timing assessment](reports/split_feasibility.md) and [payment quality report](reports/xente_quality.md). See the [data dictionary](docs/data_dictionary.md) for feature definitions.

## Reproduce the January comparison

Use a separate Python 3.12 environment and the authorized Xente archive.

```sh
python -m pip install -r requirements-ranking.txt
python scripts/xente_ranking.py
```

The script regenerates two local aggregate CSVs. The Markdown report summarizes the results. Keep private inputs and generated tables out of version control.

## Reproduce the international credit benchmark

Use a separate Python 3.12 environment with the public CC BY 4.0 Lending Club
archive from [Zenodo 10.5281/zenodo.11295916](https://zenodo.org/records/11295916)
placed locally under `data/private/credit_benchmark/` (gitignored).

```sh
python scripts/credit_benchmark.py
```

This reproduces [reports/credit_benchmark.md](reports/credit_benchmark.md) and
keeps raw data out of version control.

## Phases and stages

| Phase | Stages | Status |
|---|---|---|
| 0 · Research | Check data quality, permissions and outcome timing | Timing audits complete. Fraud confirmation delays remain unknown. |
| 1 · Data and credit | Validate features and assess loan outcomes | SuperLender stays ON HOLD (only 335 matured 15-day loans); Lending Club US CC BY 4.0 benchmark verified separately. |
| 2 · Fraud and review | Compare rankings, build case review and test decisions | Closed for research and local demo. Historical outcome timing and policy validation remain open. |
| 3 · Operations and delivery | Monitor results, test the Copilot and package the demo | Complete for fictional demo + live 6-topic DeepSeek probe (`3/6` exact, `3/6` caught & reverted, `0/6` leaked; `$0.74` left under `$2` cap). `82/89` reworded prompts optional. |
| 4 · Risk intelligence & hosting | 6-tab workspace, what-if, capacity sim, network, credit benchmark & Render sandbox | **Complete & live** on [GitHub Pages](https://batestguy.github.io/CombatFinRiskAfrica/) and [Render Free Tier](https://combatfinrisk-sandbox.onrender.com). SuperLender stays ON HOLD; Lending Club US benchmark verified. |

The project owner decides when each task starts. Tasks have no scheduled dates or duration estimates. Required checks still apply.

## Reserved evaluation

Each review covers one payment. Payment timing showed no consistent improvement. The [evaluation protocol](docs/xente_protocol.md) fixes ten daily reviews for the main comparison of LightGBM with payment amount. The evaluator passed synthetic checks and independent review. The reserved comparison is complete. Its results remain private. Any revised model or policy needs fresh evaluation data.

The owner confirmed clearance for the reports and completion of Zindi’s code-sharing requirements. This repository includes original code, synthetic tests and aggregate reports. It grants no rights to the underlying datasets.

[Master project plan](Naija%20Fintech%20Project.txt) · [Contributor guide](AGENTS.md)
