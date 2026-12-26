# Phase 2 payment review

This local demo implements a controlled-clock test. The public example is
fictional. The private walkthrough uses a genuine Ugandan payment from
the [Xente development data](data_dictionary.md) with simulated operations.
Neither establishes a live threshold, staffing capacity or legal deadline.
Completed-day rankings can use later payments. This decision cannot.

The [Stage 1 recovery rehearsal](synthetic_checks.md#rehearse-a-local-rollback)
uses a separate fictional model registry. Switching versions there leaves
this service's rules, cases and decision history unchanged.

## One payment, one decision

Use fixture v1, integer scorer v1 and policy v1. For illustration award
40 points for absolute Amount of at least 50,000 UGX and 40 for at least
three earlier payments by the same customer in [start minus one hour, start).
Record AMOUNT and ACTIVITY respectively. These are test points, not
probabilities or explanations from a trained model. Assume immediate
observation. Exclude later arrivals, simultaneous peers and FraudResult.
Known empty history counts as zero. Unavailable history makes scoring unavailable.

Route to REVIEW for any of SCORE_LIMIT (80 or more), VELOCITY (five or
more prior payments) or LIST_MATCH (fictional list only). Keep all hits
in that order and create one case. Otherwise return NO_REVIEW. Neither
action moves money. No daily quota suppresses an alert.

All times below are UTC on the same fictional day.

| Time | Evidence and expected result |
|---|---|
| 10:00:00 | POST /score receives payment P1, retry key K1, +60,000 UGX. Prior starts at 09:00, 09:20 and 09:59 qualify. No list match. |
| 10:00:01 | D1 scores 80 with AMOUNT and ACTIVITY. SCORE_LIMIT triggers REVIEW. |
| 10:00:02 | Commit D1 and open case C1 together. Deadline is 10:30:02, fixed at creation plus 30 minutes. Respond after commit. |
| 10:00:03 | Queue C1. Show reason, score, creation time and deadline. Sort open cases by earliest deadline then case ID. |
| 10:05:03 | Authorized reviewer R1 claims C1 after five minutes in queue. |
| 10:12:02 | R1 closes the case without escalation, citing verified test receipts for the burst. Close after 12 minutes. Preserve D1 and the original alert. This is no fraud label. |

Store the event key, retry key and normalized request digest, cutoff,
immutable evidence snapshot, versions, threshold, score, reasons, action
and timestamps. Append reviewer, rationale, time and disposition to the
timeline. Measure request to response separately from queue wait and
creation to disposition. All example times are simulated.

## Acceptance checks for implementation

Reset the fixture for each check. Advance the clock without sleeping.

| Variation | Expected observation |
|---|---|
| Normal and boundary | With three prior events, +49,999 scores 40 and creates no case. +50,000 scores 80 and opens one. A peer at 10:00 adds zero. A later payment cannot alter D1. |
| Rule breach | Five prior events and +1 UGX yield 40 and VELOCITY. A list match alone also opens a case. All three hits still open only one. |
| Expiry | Leave C1 open. GET /case/C1/status shows one second left at 10:30:01, zero and due at 10:30:02, then zero and overdue at 10:30:03. Closing exactly at deadline is timely. Keep late cases visible and preserve any breach after closure. |
| Retry | Concurrent K1 submissions and a retry after closure return D1 and C1 unchanged. A changed amount under K1 conflicts. Enforce one decision per payment even under a different key. Roll back both writes on case failure. |
| Replay | Freeze original clock, snapshot and versions. Require exact integer score, reasons, hits and action. Create no events. A comparison at threshold 81 yields NO_REVIEW for P1 and leaves R1 history intact. |
| Offline | Disable hosted assistance. Use a local reason template with identical score and routing. If the scorer itself fails, return null score and SCORER_UNAVAILABLE with one manual case and the same clock. |
| Validation and access | Reject missing keys, invalid units or malformed times before writing. Deny unrelated reviewers read and write access. Reject disposition without rationale. |

## Staffing and escalation proposal for the local demo

Use two reviewers with continuous coverage as the starting exercise.
Repeat with one reviewer and with a daily pause on new claims from
12:00 inclusive to 13:00 exclusive UTC. Finish work already claimed.
These are stress tests. Actual shifts and handling times are unknown.

For a reproducible comparison, start empty, create each qualifying case
two seconds after payment start and enqueue one second later. Use the
rules above with an empty list and available scorer. Assume immediate
claim when free and fixed handling times of 5, 10 or 15 minutes. Drain
the queue after arrivals stop. Count closures strictly after deadline
and measure the longest wait from enqueue to claim. Equal-time cases
use stable case order. The worked example above includes a deliberate
manual wait. Its timing is separate from these scenarios.

| Situation | Proposed behavior |
|---|---|
| All reviewers busy or absent | Keep every case in deadline order. Report the waiting count, longest current wait and oldest waiting case age. Never pause or reset the deadline. |
| Slot becomes free | Offer the earliest eligible case. Allow one active claim per reviewer and one reviewer per case. A competing claim must refresh. |
| Five minutes remain | Mark the open case at risk for the assigned reviewer or the queue lead if unclaimed. |
| Deadline passed | Flag the breach once for the shift lead, even if unclaimed. Keep the case open and the assigned reviewer responsible. |
| Still open ten minutes after deadline | Flag once for the duty manager. If no lead or manager is available, retain a visible unacknowledged item for handover. |
| Shift change | Require an explicit handover or return to queue with reason. Keep the original deadline and record both actors on transfer. |
| Disposition | Only the authorized current assignee can close or refer with rationale. A lead must take ownership before closing a case. Referral stays open until final disposition. |

All flags stay inside the demo. No messages, automatic closures or
payment actions. Store each escalation once per case and level. On
restart, recover missed levels for open cases and preserve late closure
evidence for closed cases without raising new alerts for them.

For C1 left open, check the warning at 10:25:02, no breach at 10:30:02,
lead flag at 10:30:03 and manager flag at 10:40:02. Repeated checks must
leave one flag per level. Closing at 10:35:02 preserves the breach and
suppresses the manager flag. With three simultaneous cases and two free
reviewers, the third waits. During the pause a 12:00 creation is already
overdue when claims resume at 13:00.

## Running the service

Run `python -m scripts.demo_review` for a disposable exercise. For persistent
local use, supply distinct random bearer credentials through the launching
process environment only. DEMO_INGRESS permits scoring, DEMO_R1 and DEMO_R2
permit review, and DEMO_LEAD permits oversight. Unset roles are disabled.
Set DEMO_PAUSE=1 to exercise the noon pause. Start a single local process
with `python -m uvicorn src.serving.api:app --host 127.0.0.1 --no-access-log`.
The private SQLite file is data/private/demo.sqlite3. Use fictional inputs
only. The synthetic marker cannot verify the origin of caller-supplied data.

Send Authorization with the Bearer scheme. POST /score also needs an
Idempotency-Key. See scripts/demo_review.py for the request format.
History is a trusted fixture of same-customer UTC starts known at cutoff.
Use one entry per prior event, including ties. Null means unavailable.
GET /queue lists visible summaries. POST /case/{id}/action requires
`action`, `rationale` and the integer `revision` shown when the reviewer
made the decision. Use claim, release, refer or close. The lead can release
or take over an assigned case using takeover before closing. GET
/case/{id}/status and GET /case/{id}/replay require ownership or lead access.
Replay supports version 1 only and rejects unknown versions.

### Saving an action safely

1. Read the revision from the selected queue item for a claim, or from
   the authorized case status for an assigned case. It starts at zero.
2. Submit that exact revision with the action. Never refresh the revision
   silently just before sending. Each accepted human action advances it
   once, including a referral that leaves the owner unchanged. Automatic
   time warnings do not invalidate a draft or extend a deadline.
3. Older clients that omit the revision receive 422. A stale revision
   on a visible case returns 409. Access restrictions still apply. Reload
   the queue and read the updated case before deciding again.
4. If the save succeeded but refreshing failed, the action stands. Refresh
   the queue only. If the save response was lost, use **Refresh queue**
   in the same tab to check the receipt. A missing receipt is inconclusive.
   Check history or ask the lead to verify before submitting again.

The dashboard creates one random `action_id` per submission (32 lowercase
hex characters). API callers may omit it, losing receipt lookup. For the
same reviewer role and ID, repeating the same case and normalized action
returns the recorded result. Changing the case, action, rationale or
revision returns 409. A new action and its receipt commit together.
The local database creates the receipt table on startup if missing.

GET /action/{action_id}/receipt returns only the recorded action kind to
the same reviewer role, even after release or closure. It does not restore
case access. The browser keeps the pending lookup in memory. Reloading,
disconnecting or starting another submission loses that lookup. Receipts
persist in the local database. The demo uses role credentials, so it cannot
distinguish people sharing the same role key.

Authorized status includes `eligible_history`. These are UTC starts within
the previous hour, including the lower boundary and excluding simultaneous
payments. The chart groups duplicate starts and preserves fractional
seconds in the evidence list. The confirmed reasons and rule hits determine
the explanation. An offline scorer can leave visible history without
producing an activity score or velocity hit.

The example's delays illustrate the stages. The service enqueues at case
creation in the same transaction. Times are Unix seconds. Flags appear
on the next successful queue, status, score or action request. The manager
flag is visible to the lead, with no separate inbox or background delivery.
For unassigned cases, `oldest_wait` measures the longest uninterrupted
wait in seconds since creation or most recent release. Before this
correction it included time with a reviewer. Use `oldest_waiting_case_age`
for the original creation-based measure. Both return zero when nobody
is waiting. The longest wait and earliest deadline can belong to different cases.

The local handler logs the 99th percentile after 100 successful score
requests over the latest 1,000 per process, excluding network transit.
No measured production latency or staffing claim follows from this demo.

Live staffing would require observed handling times, coverage and an
agreed tolerance for late cases.
