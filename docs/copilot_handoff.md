# Stage 3 handoff · Risk Intelligence Copilot

**26 December 2026 · US$2 total approved for the DeepSeek pilot.**
The owner approved paid development and testing using DeepSeek Flash
through LangChain. The limit covers every run, retry and live evaluation
combined. It does not renew when a session, process or container restarts.
Any increase requires a new owner decision.

The [project plan](../Naija%20Fintech%20Project.txt) records the decision
in section 17, spending controls in section 05 and the evaluation design
in section 11. The latest progress entry is in section 18.

## What is ready

The [packaged fictional demo](compose_demo.md) passed local and GitHub
checks. Those checks exercised payment review, training and recovery.
They made no paid model calls. The Copilot, its spending controls and
the live benchmark have yet to be implemented or tested.

## Before the first paid request

1. Verify current prices and record their effective date. Keep the
   API key outside the repository and load it only in the calling process.
2. Track spending and pending requests in one durable ledger. Reserve
   the maximum possible cost before every call, including retries.
   Reconcile billed usage before releasing a reservation. If prices,
   costs or remaining funds cannot be verified, use the offline template.
3. Test concurrent requests, restart, timeout and budget exhaustion
   with simulated responses. Automated checks must never contact the
   paid provider. Keep the weekly news workflow disabled and outside
   this budget.
4. Use only fictional cases, synthetic tool results and cleared public
   excerpts. Keep tools read-only and scoring independent. Check
   explanations against the approved facts, abstain without evidence
   and require human review before sending any notice.

## Evaluation handoff

Freeze 100 held-out questions before evaluation. Report template, mocked
and paid results separately. If the cap stops the live run, record the
number completed, the remaining questions and the cost. Leave unrun
questions pending. Keep private records, prompts and credentials out
of the published evidence.
