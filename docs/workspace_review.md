# Phase 2 workspace review · 22 December 2026

## Methods audit follow-up · local corrections verified

The [methods audit](../reports/methods_audit.md) identified four more
defects after the initial integration. This follow-up supersedes its
open status for those defects only. The scenarios use fictional payments.

| Failure | Correction | Recheck |
|---|---|---|
| An outdated lead action affected a new owner | Compare the displayed revision within the transaction that records the action. | Stale release, takeover and close leave the new state and deadline intact. Simultaneous referrals on the same revision record once. |
| A saved referral appeared to fail | Keep confirmation when refreshing fails. Look up a receipt when the response is lost. | A dropped referral, return or close response can be reconciled after refresh. A request that never arrived has no receipt. |
| Earlier payments vanished at millisecond precision | The service selects eligible timestamps. The list retains fractional seconds and the timeline separates recent markers from the current payment. | Five starts 100 microseconds before payment appear as five. Simultaneous starts stay excluded. |
| The explanation claimed a velocity rule fired during fallback | Read recorded hits and reasons. | Both layouts cover the combined, list-only, velocity-only and unavailable cases. |

The initial regression checks failed before the fixes. An independent
review then found a draft race between queue and detail reads and a gap
when a lost save response removed the case from view. Both were corrected.
The independent recheck verified that a stale note never enters the form
and a closed action can be confirmed with an empty queue.

Rebuilding twice produced identical files. All 56 tests passed including
29 service and six browser checks. The disposable demonstration closed a
case, preserved the retry and reproduced the original decision. See the
[action contract](payment_review.md#saving-an-action-safely) for the
revision requirement and limits of receipt lookup.

## Phase 2 follow-up · 23 December 2026

The queue now separates current waiting time from case age. In the
controlled two-case check the longest current wait was 150 seconds,
the oldest case was 210 seconds old and its original deadline still
had 1,590 seconds remaining. The score log matched the 99th ordered
handler duration for 100 successful requests after a rejected input.

Edge ignored the initial profile preference. A disposable offline profile
then used the browser's own zoom command. Edge reported 200% with device
scale fixed at one. Both layouts had a 665 × 336 CSS pixel viewport and
665-pixel document width. In both, the reviewer could jump to the form,
enter a note, refer the case and verify one referral in its history.
This scripted check leaves staffed workload and analyst observation open.
No model, live payment, external notice or deployment was involved.

## Earlier integration review

**Decision after recheck** City portraits is integrated with the local
service. The two high findings passed independent browser review before
integration. The findings below describe the original reproductions.
Line references refer to the original template at commit 6e8c2ca.

## Findings in priority order

1. **High · Evidence survives loss of access.** In the existing connected
   workspace, claim a fictional case as R1. Have the lead take ownership
   and then submit the old form as R1. The service rejects the action
   and the case stays claimed by the lead. The old chart remains visible
   and the form is enabled again, even after a failed queue refresh.
   See [request handling](../payment_review.html#L74-L89),
   [submission](../payment_review.html#L91-L95) and
   [service ownership checks](../src/serving/review.py#L183-L184).
   On access loss, remove protected detail and the affected draft and
   invalidate the selection. On a network failure, mark the view stale
   and disable writes until ownership is verified. Test denial followed
   by a failed refresh and recovery. Never retry a disposition automatically.
2. **High · A draft can change the intended action.** In all three
   views, select Refer to lead for FR-1048, type a reason, inspect
   FR-1049 and return. All 300 test characters survived, but Close case
   replaced Refer to lead. Saving now would submit a different decision.
   [Form and draft state](../payment_review.html#L59-L64) store the
   rationale alone. Store the chosen action with the reason per case.
   If it becomes ineligible, require an explicit new choice. Verify that
   a restored referral stays open and records exactly one referral event.
3. **Medium · Search can hide the actionable case.** After claiming
   FR-1049, search for a missing ID. The queue reports no matches
   while the previous decision form remains active. Reconcile the
   [filtered list](../payment_review.html#L41-L46) and detail on search
   and tab changes. Preserve the draft and show a clear empty state.
4. **Medium · Keyboard focus is lost.** At 375 pixels, tab from search
   to the first case and press Enter. The visible focus ring disappears
   when [selection rebuilds the list](../payment_review.html#L106-L108).
   Focus moves to the document body. Move focus to the case heading and
   provide a return control that restores the queue position and filter.
5. **Medium · Simultaneous payments overlap.** Five eligible synthetic
   events with identical starts yielded five dots at the same horizontal
   position in the [timeline](../payment_review.html#L51). Group identical
   times with a count and accessible details. Preserve the underlying
   count and exclude events at the current payment time.
6. **Medium · Controls require extra scrolling.** At 1360 × 768 the
   top of Save action was 827 pixels from the page top in the baseline,
   1,120 in City portraits and 1,212 in the private preview. At 375 × 812
   the private case starts at 982 pixels. Offer a compact review mode
   and a keyboard-accessible jump to the form. Retain both city captions
   and keep news outside the decision area.

## Evidence and limits

Browser checks covered the baseline, the illustrated City portraits page
and the private photo preview with network access disabled. Images loaded
and document widths matched 375, 680, 768 and 1360 CSS pixels. The 680-pixel
check approximates a narrower layout. Actual 200% browser zoom and observed
analyst usability remain untested. Reduced motion started news paused.

Both redesigns exposed both routing reasons for FR-1048. Replay kept review
at 81 points because the velocity rule still applied. Waiting cases showed
no chart before claim. An explicit referral, closure and subsequent claim
worked in the synthetic exercise. The separate connected test used a
temporary database, a controlled clock advanced by 41 minutes and a lead
takeover. The overdue state and manager event appeared after refresh.
The offline service demonstration also reproduced the original decision.

No private images, source records, access keys or screenshots are included.
Weekly research remains disabled. Phase 3 and the hosted assistant are on hold.

## Resolution and regression evidence

1. Denials clear the selection, evidence and drafts. A network failure
   removes the form and marks the queue stale. Refresh checks ownership
   before restoring any surviving draft. The interface learns about a
   transfer on the next request. It does not receive push notifications.
2. The action and reason travel together per case. A reviewer must choose
   a disposition explicitly. A change of owner discards the old draft.
   The independent check restored 300 characters and recorded exactly one
   referral without closure. A stale close returned 404, and an aborted
   refresh kept the prior chart and form hidden.
3. A search or tab that hides the selected case clears its detail.
4. Selecting a case focuses its heading. Back to queue restores keyboard
   focus and the queue scroll position. Go to decision focuses the reason.
5. Tied timestamps share a marker and a count in the evidence list. Five
   prior events and a simultaneous peer yielded one ×5 group.
6. Compact view hides decoration and shortens the form. At 1360 × 768 the
   bottom of Save action measured 706 pixels from the top in the private
   view. At 375 × 768 the jump brought the button into view.

The final suite passed 28 tests with Edge and Playwright available. The
[browser checks](../tests/test_review_browser.py) cover the baseline, both
standalone designs and a temporary connected service. The private preview
was checked separately. Actual browser zoom and analyst observation remain
open. The initial connected test raced server startup and now waits for
readiness. No external news or model calls were needed.
