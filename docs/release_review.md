# Stage 5 evidence and release boundaries

## Next session

1. Run `python -m scripts.check_demo_replay` from the project root. Confirm
   both replays match. Check `docker compose ps` before relying on the
   [local dashboard](http://127.0.0.1:8000/). For startup or recovery use
   the [container guide](compose_demo.md). The offline files work independently.
2. For the presentation, follow the [archive instructions](../README.md#start-offline).
   A fresh checkout needs a local build. Extract the ZIP, open `Start here.html`,
   then choose **Open payment review**. On FR-1048, preview the notice in
   **Open Copilot**, close it and replay the decision. The five earlier
   payments still trigger review when the threshold rises to 81.
3. For release verification, match `git rev-parse HEAD` to the commit in
   [GitHub Actions](https://github.com/batestguy/CombatFinRiskAfrica/actions/workflows/fictional.yml).
   The four hosted jobs cover the service, offline assistant, training and
   container rehearsal. Repeat the browser and extracted archive checks
   locally after interface or packaging changes.

### Open work and prerequisites

- **Hosted assistant.** Live 6-topic probe complete (`3/6` exact, `3/6` caught & safely reverted, `0/6` leaked; `$0.000692` actual spend, `$1.2602` held of `$2.00` cap). Keep `82/89` remaining reworded prompts optional and never reset the ledger.
- **Research.** SuperLender remains **ON HOLD** pending dated outcomes across loan terms. Separately, the Lending Club `CC BY 4.0` US benchmark (`1,347,681` loans, LightGBM AUC `0.6685`) validates the forward-time pipeline without transferring to Nigeria. Preserve the completed Xente reserve.
- **Regulatory answers.** Owner internal self-review is complete for demo scope (`docs/clause_review.md`, not formal legal advice). Keep assistant abstentions until qualified counsel clears real clauses.
- **Public demonstrations.** Two `$0/month` public deployments are live: GitHub Pages (`https://batestguy.github.io/CombatFinRiskAfrica/`) and Render Free Tier isolated backend (`https://combatfinrisk-sandbox.onrender.com`). Keep the news workflow, private studies, and local ledgers outside public builds. Weekly searches remain disabled.

## Phase 4 local delivery · 29 December 2026

All Phase 4 Stages 1–8 work is built and verified:
- **Live DeepSeek Flash (`deepseek-flash`):** `8` verified settled calls (`USD 0.000692184` actual; `USD 1.260212184` total held / `$2.00` cap); 6-topic probe matched `3/6` verbatim (`credit`, `stress`, `regulation` abstention) and safely caught & reverted `3/6` (`fraud`, `portfolio`, `monitoring`; `0/6` leaked).
- **International credit benchmark (`CC BY 4.0`, Zenodo `10.5281/zenodo.11295916`):** `1,347,681` US Lending Club loans (`2007–2018`), untouched `2016–2018` test (`n=518,334`): Logistic AUC `0.6659`, LightGBM AUC `0.6685` (6.4× D10/D1 spread). SuperLender remains **ON HOLD**.
- **Owner internal legal self-review:** Completed in `docs/clause_register.csv` & `docs/clause_review.md` (not formal legal advice); PostgreSQL 17 scoped clause test passed.
- **Free-tier isolated sandbox:** LIVE at [https://combatfinrisk-sandbox.onrender.com](https://combatfinrisk-sandbox.onrender.com) (`$0/month` Render Free Tier, Frankfurt, `srv-dcprj6nlot8c739ef5cg`). Verified live over HTTPS (health, docs, 401 unauth, 2 isolated sessions, replay, cross-session 401, action isolation, reset). GitHub Pages remains the static fallback.
- **Portable archive:** `CombatFinRiskAfrica.zip` embeds all updated reports including `reports/credit_benchmark.md`.

## Portable presentation · 27 December 2026

The local handoff archive contains a start page, two offline layouts,
the system diagram, a recording of the earlier interface and both slide
formats. The start page embeds the decision brief, assistant evaluation,
stress and monitoring reports, recovery guide and photograph credits.
The builder uses named inputs only. The private branded preview stays local.

The Copilot dialog displays a fictional record offline. In connected mode
it reads the existing authorized case brief. No note goes to a provider.
All six examples were checked against the evidence module. Both extracted
layouts passed offline at 375 and 1360 pixels, including replay and a saved
referral. The video loaded with a 60-second duration. The current checks
are local. Previous hosted run results apply only to the revisions tested.

The owner requested publication of the repository changes since 494afbf.
This release covers the fictional demo, code and supporting documentation. Use the [decision brief](../reports/decision_brief.md) to
distinguish historical evidence, synthetic checks and blocked claims.

| Artifact | Review outcome |
|---|---|
| Service, console, tests, workflows and frozen prompts | Fictional fixtures and code. No ledger, prompts from customers, credential files, operational logs or fitted objects needed. Keep the paid runner outside hosted checks. |
| Recording | One minute of silent offline screen captures and labelled explanation cards. Reuses the existing editorial preview and its photographs. See the photograph credits below. |
| Assistant and scenario reports | Synthetic assumptions and aggregate test results only. No legal clearance or borrower predictions. |
| Brief, credit card and historical report links | Restate prior research scope and previously documented limits. No new restricted evaluation results are included. |
| Private work | Exclude archives, fitted objects, private cards, local ledgers, source records, news previews and the reserved report. The owner logo is outside this change. |

Existing files serve as the portfolio references for the
[queue](../reports/xente_policy_v1.md), [fraud card](../model_cards/xente.md),
[burden and fairness](../reports/operational_fairness.md),
[clause mapping](clause_review.md) and [drift](../reports/synthetic_monitoring.md).
Keep generated tracking stores and drift HTML local.

## Rehearsal

Open the [recording](../demo.mp4) or [offline screen](../prototypes/editorial.html).
Follow the [case steps](portfolio_evidence.md) and run the payment demo.
Compare the independent four-payment example with `python -m scripts.copilot_demo`.
It uses rule points, not a fitted predictor. The historical model comparison
belongs in its own evidence report. Inspect the July cutoff, excluded repayment,
refused notice and fictional input alert. For a local human pause use
`python -m scripts.copilot_demo fraud --review` in the evaluation environment.
No assistant output can be sent. To rebuild the recording use Playwright
1.65.2 with Edge, FFmpeg 9.0.2 and `python -m scripts.record_walkthrough`
in a local environment with the service requirements.

## What changes when weekly review capacity halves?

Use Python 3.12 with requirements-ranking.txt and run
`python -m scripts.compare_demo_capacity`. The same fitted logistic model
and amount rule rank the same completed days at both limits. The comparison
was reproduced locally and in an isolated training container.

| January 2019 UTC | Daily slots | Weekly reviews | Outcomes available among reviews | Amount hits | Model hits | All available flags |
|---|---:|---:|---:|---:|---:|---:|
| 9–15 | 10 | 70 | 50 | 50 | 50 | 110 |
| 9–15 | 5 | 35 | 25 | 25 | 25 | 110 |
| 16–22 | 10 | 70 | 50 | 50 | 50 | 288 |
| 16–22 | 5 | 35 | 25 | 25 | 25 | 288 |

A flag here means an invented amount above UGX 7,500. After a simulated
48-hour wait, outcomes for the final two days are still pending. Halving
capacity halves the number of known hits in this exercise. The tie gives
no evidence of real-world equivalence or arrival-time performance.

## Closeout on 27 December 2026

The tracked-only quickstart at e67b266 ran without a paid key. Both
replays matched. All 14 pilot and scenario checks passed again. On a
separate source-only Compose build, `make demo` started three healthy
services. Anonymous queue access failed as expected. The fictional
payment closed, retry and replay matched and registry status reported
PostgreSQL. The temporary project was stopped with volumes retained.

## Hosted verification on 27 December 2026

[GitHub Actions run 52093004288](https://github.com/batestguy/CombatFinRiskAfrica/actions/runs/52093004288) passed all four jobs on
`9efb4a4` after the push to main. The service and replay checks, offline
assistant and budget tests, training and recovery suite, and container
walkthrough through restart and shutdown passed. This was a repository
release. No service was deployed. Paid evaluation, operational use and
reviewed legal content remain open.

## Recording credits

The recording shows the same framed Wikimedia Commons previews as the
editorial workspace. The photographs provide geographic context only.

- [Lagos skyline](https://commons.wikimedia.org/wiki/File:Lagos_skyline.jpg) by Clara Sanchiz. The photograph and framing retain [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/).
- [Kampala skyline](https://commons.wikimedia.org/wiki/File:Kampala_skyline.jpg) by Todd Huffman, framed for display under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).
