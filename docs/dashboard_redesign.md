# Payment review design and decisions

## Current selection

The owner selected [A · City portraits](../prototypes/editorial.html).
It pairs Lagos, Nigeria with Kampala, Uganda in a six-tab Phase 4 workspace
(Executive overview, Payment review with what-if sandbox, Capacity & impact,
Fraud network, Model & credit evidence, and Copilot workflow). On reload,
both offline layouts rotate automatically across five themes with a fixed
22% illustrated watermark. The [comparison](../prototypes/compare.html)
opens both layouts. The public static site runs on GitHub Pages
(`https://batestguy.github.io/CombatFinRiskAfrica/`), and the isolated
per-visitor backend runs on Render Free Tier
(`https://combatfinrisk-sandbox.onrender.com`). The local review service
uses this same City portraits layout.

The repository uses original denomination drawings. A private preview
uses naira photographs from [Ismail Seghosime](https://www.pexels.com/photo/currency-in-nigeria-5671470/)
and [Daggash Farhan](https://www.pexels.com/photo/close-up-of-nigerian-naira-banknotes-in-detail-30971750/).
Those images and the private HTML stay local pending reproduction review.
The currency artwork identifies the Nigerian project. Payment amounts
remain in UGX throughout the synthetic Uganda study.

## Private news experiment

Five saved reports rotate every five seconds. Readers can pause, move
between reports or expand all sources. Reduced motion starts paused.
Each card provides the region, publication date, original link, publisher
and an illustrative photograph. The selection favours Nigerian stories,
then other African and international reports. The selection reflects
editorial judgement, with no audience popularity measurement.

The weekly task is disabled. Rotation reads the saved edition without
running searches. News never enters scoring or the case history.
Phase 3, stage 3 is the decision point for a possible DeepSeek workflow.
The existing architecture specifies one read-only assistant. Research,
verification, summarisation and publishing are proposed responsibilities.
Separate agents, recurring runs, spending and release remain undecided.
The [Copilot pilot budget](copilot_handoff.md) excludes this news workflow.
Keep source dates, distinguish allegations from findings, check rights,
and retain the last verified edition if an update fails.

## Original design brief

## Direction

Design for a reviewer taking over a queue mid-shift. The first glance should
answer which case needs attention, why it was routed and what the reviewer can
do next. Give the Uganda study a sense of place without implying a specific
transaction happened in Kampala.

Use a narrow documentary photograph beside the study title on the demo
overview. Keep the working screen compact, with a small study identifier,
a warm paper background, dark ink text, deep lake green for selection,
amber for warnings and red for breaches. Pair every status color with words
and an icon. Use tabular numerals for amounts and time. Replace the generic
shield with a small sequence of payment marks ending at a deadline tick.

## First prototype

| Queue | Selected case | Decision |
|---|---|---|
| Earliest due first | Amount, time and payment reference | Owner and time remaining |
| Case reference and all routing reasons | Prior-hour payment timeline | Claim or hand over |
| Waiting, assigned or overdue | Point breakdown and independent rule hits | Reason and explicit action |
| Search and filters | Expandable audit trail and replay | Saved action confirmation |

Use three columns only when the evidence stays readable. On smaller screens,
keep the current two-pane structure. On phones use a queue and a separate
case view with a return link that restores the filter and scroll position.
Keep the deadline and save action accessible without covering focused fields.

### The case to design around

The fictional FR-1048 has a UGX 125,000 payment and five prior payments in
one hour. The current list shows only the first rule. Show both reasons.
Draw the five starts on a time axis and label the third and fifth events.
The third qualifies for 40 activity points. The fifth triggers a separate
velocity rule. Amount adds 40 points. A score of 80 reaches the demo cutoff.
Raising that cutoff to 81 still sends this payment for review because the
velocity rule remains active. Show this explanation beside replay.

Use only the available timestamps. No prior amounts, merchant identities,
geolocation or fraud probabilities can be inferred. Show unavailable history
separately from a known empty history. Hide evidence until authorized.
Only display urgency and ownership when a case is still open. Show the
recorded outcome and completion time on closed cases.

## Research and photographs

[Stripe Radar risk insights](https://docs.stripe.com/radar/reviews/risk-insights)
shows risk factors and related payments. Adapt that pattern to the project's
same-customer history only. [W3C guidance on color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)
supports redundant text and shape cues. These are design references.
No analyst interviews or usability results are assumed.

| Candidate | Placement and credit |
|---|---|
| [Kampala skyline](https://commons.wikimedia.org/wiki/File:Kampala_skyline.jpg) | Preferred overview photograph. Todd Huffman, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). Label it as context for the Uganda study. |
| [Mobile Money Kiosk](https://commons.wikimedia.org/wiki/File:Mobile_Money_Kiosk.jpg) | Optional background page only. Bukulu Steven, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Keep identifiable people and businesses separate from flagged cases. Share any adapted photo under the same licence. |

Before use, inspect the actual crop, review identifiable subjects and signage,
keep local optimized copies and record author, title, source, licence and edits
in visible credits. Do not load third-party images during a case review.
Never use documentary photography as a customer avatar or as evidence.
Keep the synthetic label visible in both modes.

## Stages and checks

1. Compare two HTML sketches with identical fixtures. A uses a compact
   skyline strip. B keeps photography on the overview only. Prefer B if
   A pushes time remaining or primary actions out of view.
2. Walk through FR-1048 and a waiting case. Ask a reviewer to explain
   both triggers, find the next eligible case, and refer it without closing.
   Compare missed reasons, mistaken actions and time to completion with
   the original. Record observations before selecting the layout.
3. Implement the selected layout against the existing service. Preserve
   access controls, queue ordering, notes, replay and offline reset.
   Show last refresh and stale data clearly. Never present a frozen clock
   as a live countdown.
4. Check keyboard operation, visible focus, 200% zoom, 375/768/1360 pixel
   layouts, long notes, tied events, empty and failed loads, lost ownership,
   overdue cases and offline image loading. Repeat connected workflow tests.

The [workspace review](workspace_review.md) records the original findings,
their resolution and the independent checks. Analyst usability testing remains pending.
