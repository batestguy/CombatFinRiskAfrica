# Phase 2 independent clause review

> **Internal project self-review only (29 December 2026).** This register
> records the owner's internal check for the **fictional demo scope** and
> lists explicit gaps for any future live service. It is **not** formal legal
> advice, an independent counsel opinion, or regulatory compliance
> certification. The assistant continues to abstain on regulatory questions
> until qualified counsel clears approved clause text.

Keep supporting records and completed working copies private. Use redacted
evidence references only.

## Owner internal self-review pass · 29 December 2026

| Register ID | Fictional demo status | Live / operational gap recorded |
|---|---|---|
| NG01 · FCCPC digital lending | **Out of scope (demo)** — no loan or credit terms offered; credit model remains ON HOLD. | **Gap** — verify numbered Gazette, court orders, BOFIA exclusions, licence, and contracts before live lending. |
| NG02 · NDPA 2023 s. 37 | **Evidenced (internal demo)** — human reviewer gate, decision replay, and read-only Copilot verified; no money moves. | **Gap** — build customer-facing explanation, human intervention, and contestation workflow before live customer effects. |
| NG03 · NDPC GAID 2025 | **Evidenced (ephemeral no-PII demo)** — public site is browser-only; HF Space sandbox uses ephemeral per-visitor SQLite (30-min TTL) with synthetic-only marker. | **Gap** — establish formal retention, deletion, access, and transfer register before processing real personal data. |
| NG04 · CBN Consumer Protection | **Out of scope (demo)** — non-licensed portfolio demo; 30-min clock is internal only, not statutory. | **Gap** — confirm final CBN instrument (vs 2024 exposure draft), licence class, and complaint workflow before live service. |
| UG01 · Uganda DPPA / Reg. 30 | **Evidenced (local isolation)** — private Xente files stay local/gitignored, excluded from git, Pages, and HF Spaces; cross-study joins blocked. | **Gap** — verify printed Gazette dates (Mar vs May 2019), Reg. 30 cross-reference, and transfer consent before any external sharing. |

---

## Fictional demo scope review · 23 December 2026

All five questions remain **open**. This pass compared the inventory
with the [payment example](payment_review.md) and local service tests.
The source checks below cover selected provisions. No independent legal or fairness
decision was made.

In the scripted example, three earlier payments and a 60,000 UGX
payment produce 80 points. The reviewer closes the case without
escalation after 12 simulated minutes. The original alert remains.
Neither routing outcome moves funds. The 30-minute clock measures
internal case handling only.

| Register ID | What the demo shows | What still needs checking |
|---|---|---|
| NG01 | The example routes a payment. It offers no loan and sets no credit terms. | Check the FCCPC lending text, implementation update and later orders for covered products and providers. Identify any lender, partner, licence and contract before assessing a lending use. |
| NG02 | A reviewer can close a case while the original alert remains. This does not demonstrate that a customer can challenge a decision. | Check section 37 of the Nigerian Act, including exceptions and safeguards. For each route, identify the first customer effect, who can intervene beforehand and how a challenge reaches a person. |
| NG03 | The browser resets on reload. The persistent service keeps cases and receipts. A fictional input marker cannot verify the contents. | Check the NDPC directive against the Act for each purpose and role. Establish who controls inputs and logs, where copies reside, who has access and how retention and deletion are tested. |
| NG04 | Claiming and closing a case demonstrates internal review. No customer complaint or response is demonstrated. | Confirm the current CBN instrument and covered institution class. Check disclosures, complaint triggers, deadlines and remedies against an actual provider workflow. |
| UG01 | The fictional example uses UGX. The private Xente walkthrough uses a real payment and requires separate assessment. | Obtain the Ugandan parent Act and full regulations. Check research and transfer provisions against actual roles, permissions, storage countries and remote access. Currency alone cannot establish jurisdiction. |

All 29 [service tests](../tests/test_review_service.py) passed locally,
including checks for reasons, permissions, replay and expiry. These
checks leave the source and applicability questions above unresolved.

## Source check · 23 December 2026

*(Historical source notes below — see 29 December 2026 self-review status table above for current fictional-demo status.)* The dates below refer to the instruments,
not to the payment events. A publication date alone does not establish
which rules governed a particular activity. No end date or complete
amendment history has been established. Page numbers count PDF pages.

### NG01 · Nigerian digital lending

The [FCCPC regulations](https://fccpc.gov.ng/wp-content/uploads/2025/11/Digital-Electronic-Online-or-Non-Traditional-Consumer-Lending-Regulations-2025.pdf) show 21 July 2025 on page 7.
Regulations 29 and 32 (pages 20–21) tie effect to Federal Gazette
publication. Page 1 has placeholders for the issue number and date.
The [FCCPC notice of 13 November 2025](https://fccpc.gov.ng/digital-lending-fccpc-sets-january-5-deadline-for-compliance/)
confirms 21 July 2025 as the regulator's effective date and sets
5 January 2026 as the general compliance deadline. The [August copy](https://fccpc.gov.ng/wp-content/uploads/2025/08/DIGITAL-CONSUMER-LENDING-2025-LATEST.pdf)
also leaves the issue number blank. Obtain the numbered Gazette before calculating the 90-day transitions
in regulations 7 and 29. Read regulation 3 alongside the definition in
regulation 30, including the exclusion concerning institutions licensed
under the Banks and Other Financial Institutions Act.

The Commission announced an [April 2026 deadline for provisionally eligible operators](https://fccpc.gov.ng/digital-lending-rule-fccpc-goes-after-violators/).
It [announced suspension on 22 May](https://fccpc.gov.ng/wireless-application-service-providers-association-of-nig-ltd-gte-waspan-v-fccpc/)
and [reported resumption on 20 July 2026](https://fccpc.gov.ng/fccpc-resumes-digital-lending-regulation/),
describing service of the interim order in April. Check the orders,
any appeal and later directions before assigning an enforcement period.

### NG02 · Nigerian automated decisions

The [Nigeria Data Protection Act 2023](https://ndpc.gov.ng/wp-content/uploads/2024/03/Nigeria_Data_Protection_Act_2023.pdf#page=7)
shows commencement on 12 June 2023. [Section 37(1)–(3)](https://ndpc.gov.ng/wp-content/uploads/2024/03/Nigeria_Data_Protection_Act_2023.pdf#page=24)
concerns decisions made solely by automated processing of personal data
with legal or similarly significant effects. Check contractual necessity,
written legal authority with safeguards, or consent separately. Test
access to human intervention, the opportunity to give one's account
and the ability to contest the decision. An internal override alone
cannot demonstrate those safeguards.

### NG03 · Nigerian privacy directive

The [NDPC directive](https://ndpc.gov.ng/wp-content/uploads/2025/03/NDP-ACT-GAID-2025-MARCH-20TH.pdf#page=117)
NDPC/NDP ACT-GAID/01/2025 records issuance on 20 March 2025.
Check the specific transition for existing processing on page 33.
Do not apply that six-month window to the entire directive. Confirm
any later enforcement relief separately. The [Commission's implementation announcement](https://www.linkedin.com/posts/nigeria-data-protection-commission-ndpc_championingprivacyrights-dataprotection-activity-7374794194197987328-Vbmx)
confirms the directive took effect on 19 September 2025.
Review article 45 (page 52)
with Part VIII of the Act for transfers, article 49 (page 54) for
retention and exceptions, and article 50 (page 55) for later directions.
Confirm any supplementary instrument before setting a deletion date.

### NG04 · Nigerian consumer protection

The [CBN release](https://www.cbn.gov.ng/out/2019/CCD/CBN%20Press%20Release%20Bank%20Charges%20Consumer%20Protection.pdf)
confirms issue on 20 December 2019. The [cover circular and regulations](https://www.cbn.gov.ng/out/2019/ccd/cbn%20consumer%20protection%20regulations.pdf)
distinguish immediate policy preparation from submission by 31 March
2020. Neither establishes a complaint deadline. Check section 2 (PDF
page 6), section 4.1 (page 10) and sections 6.1–6.2 (page 22).
The [2024 proposed revision](https://www.cbn.gov.ng/Out/2024/CCD/EXPOSURE%20DRAFT%20REVISED%20CONSUMER%20PROTECTION%20REGULATIONS%202.0.pdf)
is an exposure draft. No final replacement was verified in this check.
Confirm general commencement, later circulars and the institution's
licence before selecting a complaint clock.

### UG01 · Ugandan research and transfers

The [ministry scan of Act 9 of 2019](https://ict.go.ug/site/documents/Data-Protection-and-Privacy-Act-2019.pdf)
leaves the commencement field blank on page 5. The [Uganda Legal Information Institute Act record](https://ulii.org/en/akn/ug/act/2019/9/eng%402023-12-31)
reports commencement on 3 May 2019. Its [regulations record](https://ulii.org/sw/akn/ug/act/si/2021/21/eng%402021-03-12)
reports 12 March 2021 for statutory instrument 21 of 2021.
Treat these as archive dates pending direct Gazette checks. The
[government copy of the regulations](https://oldsite.nita.go.ug/sites/default/files/2022-11/Data_Protection_and_Privacy_Regulations-2021.pdf#page=6)
records 29 January 2021 as the date made (page 6). The original
register link returned a web page. The government scan supplied all
52 pages. The following checks cover selected provisions only.

- For private Xente research, establish processing location and any
  relevant citizenship evidence under section 1 (page 5). Dataset
  origin alone cannot settle either question.
- Section 18(2)(f) (page 19) addresses retention for research. Assess
  overseas processing separately. Section 19 (page 20) addresses
  Uganda-based controllers and processors and identifies equivalent
  protection or consent as alternative grounds.
- Regulation 30(1)–(5) (pages 19–20) also names collectors. Check what
  was demonstrated to the privacy office and whether any onward transfer
  to a third country had express consent. Paragraph (5) refers to (3)
  for a country list, while the Gazette notice appears in (4). Verify
  the applicable list and any correction before relying on that reference.
  No destination, permission or transfer is inferred for the demo.

### UG01 publication leads · 23 December 2026

These identifiers come from indexed text. Direct page images were
unavailable for this check. Verify against the printed issues before
using any date to decide applicability.

- The [NITA-U Act copy](https://nita.go.ug/sites/default/files/2025-06/Data%20Protection%20and%20Privacy%20Act%20No.%209%20of%202019.pdf#page=2)
  points to Acts Supplement 6, Gazette 21, volume CXII. The indexed
  heading gives 3 May 2019 while the issue line gives 3 March 2019.
  Check the issue cover and supplement for a transcription error.
- The [ULII publication copy](https://media.ulii.org/media/legislation/109450/source_file/baa073e7184e20c9/ug-act-si-2021-21-publication-document.pdf#page=2)
  and [privacy office index entry](https://pdpo.go.ug/media/2022/03/Data_Protection_and_Privacy_Regulations-2021.pdf#page=2)
  both point to statutory instruments supplement 10, Gazette 23,
  volume CXIV, 12 March 2021. The privacy office link served a web
  page on direct access. This lead does not resolve regulation 30.

## 1. Establish the facts

Start with the [operator and processing inventory](processing_facts.md).
It connects all five register IDs to evidence and outstanding questions.

- [ ] Name the preparer and a reviewer with relevant jurisdictional
  expertise who did not design or approve the control. Record conflicts
  and arrange another reviewer if independence is compromised.
- [ ] Separate Ugandan Xente research, SuperLender research (Nigerian
  origin inferred), the synthetic local demo and each proposed live
  product. Never join customer identities across studies.
- [ ] For each activity identify the entity, licence, customer location,
  processing and storage countries, data recipients, purposes, decision
  authority and date under review. Record unknowns and evidence owners.
  Dataset origin alone cannot settle jurisdiction.

## 2. Verify the source

- [ ] Copy each candidate into one row per clause, activity and version
  with a unique ID. Keep the initial question and gap for traceability.
  Add parent legislation and other relevant instruments separately.
- [ ] Open the official text. Verify issuer, title, version, publication,
  commencement, transition periods and later amendments or orders.
  Record the effective period, access date, exact subsection, page and
  stable link. Distinguish historical research from proposed future use.
- [ ] Check the [FCCPC implementation update](https://fccpc.gov.ng/fccpc-resumes-digital-lending-regulation/)
  alongside the lending text and subsequent developments. Verify
  [section 37 of the Nigerian Act](https://ndpc.gov.ng/wp-content/uploads/2024/03/Nigeria_Data_Protection_Act_2023.pdf#page=24)
  separately from the NDPC directive. Confirm the current CBN instrument.
  Retrieve the Ugandan parent Act and verify the full regulations.
  Search excerpts alone are insufficient.
- [ ] Document each scope condition, exception and safeguard against
  evidence. Leave conflicting sources or missing facts open for qualified
  review. Record the reason for any exclusion.

## 3. Challenge the control

| Review question | Evidence to inspect or test |
|---|---|
| What changes for the person? | Trace a synthetic payment from score through queue, disposition and any downstream action. Identify who can reverse an outcome before it takes effect. Test unavailable reviewers and overrides. |
| Can a person obtain reasons and challenge an error? | Compare reason codes to decision-time facts. Trace a correction, complaint, human reassessment and response. Keep notices unsent. |
| What information is necessary? | Inspect purpose, processing basis, access, retention, deletion, transfer records and redacted logs. Check denied access and failed deletion. |
| Who bears review burden? | Review the [group analysis](../reports/operational_fairness.md), missing attributes and uncertainty. Never infer protected traits from activity. |
| Which clock matters? | Verify the event that starts and ends any applicable clock, time zone, exceptions and escalation. Test exact expiry and late closure. Keep the demo's 30 minutes, service response time and any verified external deadline separate. |

Use the [demo workflow](payment_review.md), [staffing limits](../reports/staffing_review.md)
and [methods audit](../reports/methods_audit.md) as leads. Record expected
and actual outcomes, environment, evidence version and test date. A
successful demo cannot establish live operation.

## 4. Record the independent decision

- [ ] Use **open** for unresolved facts or missing evidence, **gap** for
  a documented shortfall, **out of scope** for a supported exclusion and
  **evidenced** for a specific control the reviewer independently checked.
  Record reviewer, date and rationale for each decision.
- [ ] Assign each gap a remedy, owner and retest. Preserve the original
  finding and append the retest outcome. Reopen on changes to source,
  licence, product, data flow or decision logic.
- [ ] Reconcile every candidate to its reviewed rows. List unresolved
  matters and disagreements in the handoff. Research closure leaves
  separate fairness, evidence and legal decisions open.
  No register status constitutes a general compliance opinion.
