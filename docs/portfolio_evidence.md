# How I built and tested a payment review workflow

This is a research portfolio and a local demonstration. I used historical records to compare fraud screening methods and fictional payments to demonstrate how an analyst can review a decision. The demo moves no money.

[Interview slides with speaker notes](interview.pptx) or [PDF slides](interview.pdf)

## Present the Phase 4 workspace (29 December 2026)

1. Open [the executive overview](../prototypes/editorial.html#overview) (or choose **Executive overview** in `Start here.html`). Point out the three separated status badges: **fictional demo**, **measured historical**, and **on hold / paused**. Filter by **On hold / paused** to show the SuperLender credit hold and paused DeepSeek pilot together.
2. Select **Inspect FR-1048 what-if** to jump directly into case review. Open **What-if sandbox · Test changes on a copy**, click **Try threshold 81** (stays `REVIEW` via `VELOCITY`), then **Load counterexample (FR-1050)** (`NO_REVIEW` at 81). Click **Replay decision** to prove the original case never changed.
3. Open **Capacity & impact** to show the reproduced `70 → 35` weekly slot exercise (`50 → 25` mature hits) and toggle **Zero capacity** / **Zero recovery**.
4. Open **Fraud network** and switch the UTC cutoff between `09:30` and `10:24` to show future/simultaneous exclusions and the benign shared mobile-money agent terminal (`AGT-KLA-04`).
5. Open **Model & credit evidence** for the Xente capacity flip chart and the 7-gate SuperLender readiness hold (`335` of `4,368` due, 100% 15-day terms).
6. Open **Copilot workflow** and trigger **Inject invented fact** (fallback), **Regulatory guidance** (abstention), and **Request outbound notice** (refused). Emphasize that offline checks (`90/90`) stay strictly separate from the paused live DeepSeek pilot.

## Present the offline case

1. Open the [offline review desk](../payment_review.html). Start with **FR-1048**, already assigned to you. Point out the 125,000 Ugandan shilling payment and five earlier payments in one hour.
2. Ask the audience whether raising the score threshold from 80 to 81 would clear this alert. Select **Replay decision**. The score matches and review is still required.
3. Explain why. “The amount and recent activity contribute 40 points each. Raising the threshold removes the score trigger, but five earlier payments independently trigger the frequent-payment rule. The score is a set of rule points, not a probability.”
4. Choose **Refer to lead**. Enter “Five earlier payments in one hour. Request a second review of the pattern.” Select **Save action** and show **Referral recorded**. A referral leaves the fraud question open.
5. Reload to restore the five fictional cases.

## Demonstrate the service separately

From the project root run `python -m scripts.demo_review`. This uses a temporary database and a simulated clock. Follow the [service walkthrough](payment_review.md) for the decision logic.

The 60,000 Ugandan shilling example has three earlier payments. It also scores 80, but only the score rule triggers. One case waits in the queue. After five simulated minutes the reviewer claims it with 1,500 seconds (25 minutes) left. Seven minutes later the reviewer closes it after checking fictional receipts.

Point out the two final checks. Retrying the same request returns the original decision. Replaying the evidence reproduces it even after closure. The 30-minute deadline is a demo setting.

## Demonstrate recovery separately

Use the [fictional rollback rehearsal](synthetic_checks.md#rehearse-a-local-rollback).
Show the version 2 alert and the restored version 1. All 1,344 scores
and 140 selections matched the original after recovery. Both versions
saw the same doubled amounts. The alert describes the input change.
The payment service continues to use its own fixed rules.

## Explain the choices behind the demo

| Skill | Evidence to show | What I learned |
|---|---|---|
| Comparing models fairly | [January ranking study](../reports/xente_ranking.md) | At 10 reviews per day, LightGBM captured 28 of 29 provider flags and ranking by amount captured 23. At 20, amount captured all 29 and LightGBM captured 28. The preferred method depended on capacity in this sample. |
| Avoiding hindsight | [Forward validation](xente_policy_validation.md) and [rolling replay](../reports/xente_policy_v1.md) | A completed-day ranking can see later payments. For an arrival-time decision I need to reconstruct what was known at that moment. |
| Designing reliable software | [Service workflow](payment_review.md) | Trace the decision, retry, case deadline and override. Explain how retrying a request avoids opening a second case. |
| Recognizing weak evidence | [Loan timing audit summary](../README.md) | Only 335 of 4,368 repeat loans were estimated due by the last application, all with 15-day terms. I paused credit training because that narrow group could misrepresent the full population. |
| Assessing operational limits | [Review burden](../reports/operational_fairness.md) and [staffing](../reports/staffing_review.md) | Explain whose payments repeatedly enter review and what additional evidence would be needed to estimate staffing or assess fairness. |

## What I can claim

The [offline comparison](../reports/ai_evaluation.md) covers six topics. Paid evaluation is suspended pending billing reconciliation.
The current walkthrough demonstrates the payment workflow and recovery.
No live Copilot benchmark result is available.

The January comparison was exploratory. Only 17 customers had flags, and confirmation dates were unavailable. I kept amount as the [reference for further comparisons](../reports/stability_review.md). I cannot infer prevented losses, live performance or a production cutoff from these results.

The [processing inventory](processing_facts.md) shows how I separated research, simulated operations and questions a live operator would need to answer. The [review checklist](clause_review.md) documents outstanding checks. It provides no regulatory sign-off.

For a presentation, use fictional cases and previously cleared summaries. Keep private walkthroughs, source records and restricted results off screen.
