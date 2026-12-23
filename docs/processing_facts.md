# Who operates the service and where does data go?

Phase 2 evidence inventory · 23 December 2026

**The project records identify research activities and a local demo. They
do not establish a live financial operator or its licence.** No operator
agreement, licence identifier, approved product scope or production
deployment location was identified in the reviewed material. This leaves
licensing status unknown. A challenge name, dataset provider or project
owner cannot fill that gap.

Use the IDs below with the [clause register](clause_register.csv).
They point to questions for review. They do not establish jurisdiction.

## Documented activities

| Activity and register references | Data flow and purpose | Decision and limits |
|---|---|---|
| Xente research · UG01, NG03 | A private Zindi archive supplies Ugandan payment events, identifiers, timestamps, amounts and provider flags. Local scripts derive history, rankings and simulated review queues. Detailed outputs stay private. | Offline comparisons measure which flagged payments would enter review. The separate private walkthrough uses a real payment with simulated actions. Neither establishes live intervention or the customer's residence. |
| SuperLender research · NG01, NG02, NG03 | Separate Zindi loan records link July 2017 repeat applications to earlier repayment histories within this study. The local audit checks when outcomes could have been known. Nigerian origin is inferred. | Training remains suspended. The audit makes no approval, refusal or pricing decision. No borrower identities are linked to Xente. |
| Fictional payment demo · NG02, NG03, NG04 | The offline browser preview resets on reload. The connected local service accepts fictional payment details and earlier timestamps. Its persistent configuration stores decisions, retry keys, cases, events and action receipts in a private SQLite database. | Rules return REVIEW or NO_REVIEW. Reviewers can claim cases and record reasons for closure while preserving the original decision. The lead oversees cases. Neither route moves money. Shared role credentials cannot prove which person acted. |

Evidence comes from the [field definitions](data_dictionary.md),
[outcome sources](label_provenance.md), [demo workflow](payment_review.md),
[service configuration](../src/serving/api.py) and
[decision and storage code](../src/serving/review.py). The synthetic
input marker cannot verify what a caller submits. Local file paths
identify storage mechanisms only. They do not establish physical country,
backup location, remote access or deletion.

The [release record](../README.md) covers specified reports and code
sharing. Keep raw archives, row data, fitted objects and restricted
results private. Check later releases separately. Dataset permissions
do not supply an operator licence or document a live processing purpose.

## Proposed uses requiring separate facts

- **Lending · NG01–NG04.** Identify the contracting lender, any platform
  or servicer, product, customer population and decision maker for each
  approval, refusal, price or limit. No live credit workflow is evidenced.
- **Payment review · NG02–NG04 and UG01 where relevant.** Identify the
  payment provider and any outsourced reviewer. Trace what happens to
  funds before, during and after review. Establish who can stop or reverse
  an action, when a person is informed and how they can challenge it.
  The demo's deadline and case closure cannot answer these questions.
- **Hosted assistance · NG03 and UG01 where relevant.** The project
  plan limits proposed hosted inputs to synthetic cases and cleared public
  extracts. No real customer transfer is authorized by this inventory.
  Verify vendor roles, destinations, logs and retention before any change.

## Evidence needed to resolve open entries

The roles below are suggested evidence sources. No appointment is assumed.
Collect dated references in a private working copy, one per activity and
entity. Record the period covered and any contradictions.

| Register IDs | Ask | Evidence needed |
|---|---|---|
| NG01, NG04 | Product owner and licensing contact | Legal entity name, signed product and partner agreements, regulator register entry, licence class, validity dates, territory, permitted activities and restrictions. Match each service to the named entity. |
| NG02, NG04 | Operations and complaints leads | Decision sequence with the first customer effect marked, actual reviewer authority and availability, redacted override and appeal records, notices, escalation and remedy timestamps. |
| NG03, UG01 | Data steward and project owner | For each purpose identify who determines use, who acts on instructions, collection source, population and relevant locations. Obtain use terms, processing agreements, sharing permissions and evidence of the stated processing basis. |
| NG03, UG01 | Infrastructure and privacy leads | Trace collection, workstation, database, exports, logs, backups, remote support and deletion. For each hop record country, recipient, data categories, purpose, access roles, retention period, transfer evidence and a deletion or restore test. |

Keep all five entries open until the [independent review](clause_review.md)
records a supported decision for each activity. Unknown locations cannot
support a finding that no cross-border transfer occurs.
