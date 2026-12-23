# Can the review team meet the deadline?

**Staffing remains undecided.** The daily admission limit controls how
many payments enter review. It gives no assurance that someone can close
each case within the demo's 30 minutes. Keep the research limits and
demo settings unchanged pending measured operating evidence.

## Where the queue filled

The [development replay](../docs/xente_policy_validation.md) covers
2–22 January 2019 UTC. With a seven-day label delay, ten payment slots
per day and a missed-flag cost ratio of ten, both amount and tree left
most slots unused overall. Both exhausted the daily limit on individual
days and excluded later qualifying payments carrying provider flags.
Slots reset at midnight UTC. Spare capacity on a quiet day could not
help the previous day's arrivals.

The twenty-slot scenarios had no overflow in this sample. Each limit
uses its own earlier cutoff selection, so that comparison cannot isolate
the effect of additional staff. The last admission time on a full day
marks exhaustion of slots. The replay records no claim or closure time.

## Where the clock ran out

The separate [demo exercise](../docs/payment_review.md) covers 1–22
January and uses the points rules. Every qualifying alert joins the
queue. Even with two continuously available reviewers, five minutes per
case and no pause, most simulated closures missed the deadline. No
tested setting eliminated late closures. This result applies only to
that alert stream. Do not apply its late rates to the capped replay.

The simulation starts empty, enqueues one second after creation and
drains after the last arrival. The service enqueues at creation. Closing
exactly at the deadline is timely. The simulated wait measures enqueue
to claim, while the deadline includes handling. A manager flag becomes
visible on a subsequent request and provides no proof of acknowledgement.

## Evidence needed for a staffing decision

1. Record arrivals, queue entry, claims, handovers, closure and escalation
   acknowledgement in UTC. Preserve the original deadline across transfers.
   Count open overdue cases as well as late closures.
2. Measure handling time by case type, concurrent coverage, breaks,
   absences and shift changes. Record suppressed and overflow payments
   separately from cases waiting for a reviewer.
3. Agree on a maximum late fraction and acceptable oldest wait before
   comparing rosters. Replay the same timestamped alerts across rosters
   with observed service times, carrying backlog across midnight. Check
   peaks, handovers and outages on later days before approving coverage.

Run `python -m scripts.check_policy_results` and
`python -m scripts.review_capacity` with the saved local evidence.
The second command reads the existing daily table and private simulation
report. It checks coverage and summarises both without rerunning either.
Detailed figures stay in `data/private/capacity_review`.
