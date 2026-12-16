# Readiness report: Tenant repairs assistant

**Verdict: NOT READY.** 4 of 6 gates pass. Blocking production: Hand-off and Controls.

Owner: Daniel Okoro, Director of Property Services. Assessed on 2026-12-01.

## Gates

| Gate | Status | Required evidence | Questions answered |
|---|---|---:|---:|
| Hand-off | MISSING | 0 of 3 | 4 of 5 |
| Controls | PARTIAL | 2 of 4 | 4 of 4 |
| Owner and outcome | PASS | 3 of 3 | 3 of 4 |
| Evaluation | PASS | 4 of 4 | 3 of 4 |
| Cost per resolved case | PASS | 3 of 3 | 4 of 4 |
| Running it | PASS | 4 of 4 | 4 of 4 |

## What blocks production

### Hand-off: MISSING

| Still needed | Who | By when |
|---|---|---|
| Written hand-off rules, including the thresholds that trigger them. |  |  |
| The receiving team's agreement to the queue, volume and response time. |  |  |
| A screenshot or walkthrough of what the receiver sees for a handed-off case. |  |  |

What the team says today:

- *What makes the system pass a case to a person?* The assistant says it cannot help and gives the office phone number.
- *Who receives it, in which queue, and within what time?* Not agreed. The repairs desk and the contact centre each expect the other to take it.
- *What does that person see when the case arrives, and do they have to ask the customer again?* Nothing. The tenant has to explain the problem again.
- *How many hand-offs a week can the receiving team take, and what is the forecast?* The pilot passed on 25 requests a week. Nobody has said how many they can take.

### Controls: PARTIAL

| Still needed | Who | By when |
|---|---|---|
| A retrievable record of inputs, outputs and decisions for a sample case. |  |  |
| Signed approvals from each function that must agree before launch. |  |  |

What the team says today:

- *What personal or sensitive data does the system see, store or send out, and where?* Name, address, phone number and photos of the home. Retention is set to one year.
- *What stops the system giving an answer it must not give, and how was that tested?* It cannot give gas or electrical advice. Tested with 40 trick questions.
- *Can you show, for any past case, what the system was given, what it said and why?* Not for every case. Messages are kept, but not the reason a trade was chosen.
- *Which risk, privacy or compliance approvals are needed, and which are in hand?* Privacy and health and safety. Neither has been asked yet.

## Evidence on file

- **Hand-off:** reports/cost-pilot.md, table 3
- **Controls:** docs/data-flow.md; reports/guardrail-tests.md
- **Owner and outcome:** minutes of the October steering meeting, item 4; docs/baseline-july.md; docs/target.md
- **Evaluation:** tests/repairs-v2, 9 October; docs/pass-bar.md; reports/evaluation-17-november.md (88%, all emergencies recognised); docs/release-checklist.md, step 2
- **Cost per resolved case:** docs/resolved-case.md; reports/cost-pilot.md, 600 cases over six weeks; docs/target.md, section 2
- **Running it:** service dashboard, "Repairs" page; docs/on-call.md; docs/incidents.md; reports/switch-off-rehearsal.md
