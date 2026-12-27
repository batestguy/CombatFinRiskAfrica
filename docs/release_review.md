# Stage 5 evidence and release boundaries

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
