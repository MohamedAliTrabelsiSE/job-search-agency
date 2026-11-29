# Reviewed employer eligibility evidence

Sponsorship, relocation assistance, remote work countries and hiring locations are
separate questions. A missing answer stays uncertain until evidence is recorded,
reviewed and interpreted. This local workflow stores exact employer-source quotes;
it does not contact anyone, read mail, run models, submit applications or add resume
claims. The source reference can identify a public employer page or an already
observed private employer response. Keep private responses and this store out of Git.

## Record, review and reassess

Use an existing job's original `card.json` and the profile root used for that run.
Save the observed quote verbatim in a local text file. These PowerShell examples
use fictional paths and references; substitute the actual observed evidence.

```powershell
.\.venv\Scripts\python.exe src/verification.py --root tmp/my-demo record --card tmp/card.json --field visa_sponsorship --quote-file tmp/employer-quote.txt --source "https://example.com/employer-reply/123"
.\.venv\Scripts\python.exe src/verification.py --root tmp/my-demo show
.\.venv\Scripts\python.exe src/verification.py --root tmp/my-demo review --id RECORD_ID --decision accepted --reviewer "Actual operator name" --reason "Read the original reply and confirmed sponsorship for this exact opening."
```

`record` prints a unique record ID and initially marks it `unreviewed`. It preserves
the quote exactly, including whitespace. `--observed-at` accepts an ISO-8601 timestamp
with timezone; omit it only when the evidence was just observed. Dates in the future
are rejected. Old evidence does not become fresh by recording or reviewing it today.
The accepted field names are `visa_sponsorship`, `relocation_assistance`,
`remote_countries` and `work_locations`.

Review means the named operator actually inspected the source, its applicability
to this opening, its meaning and its date. Use `rejected` for irrelevant, unsupported
or withdrawn evidence. A later rejection revokes earlier acceptance while retaining
the review history:

```powershell
.\.venv\Scripts\python.exe src/verification.py --root tmp/my-demo review --id RECORD_ID --decision rejected --reviewer "Actual operator name" --reason "Employer withdrew sponsorship in a subsequent response."
```

Acceptance is an operator attestation, not independent authentication of a source
or proof that an AI agent ran. The CLI cannot establish that a named reviewer really
read an employer reply. An assistant must not invent an acceptance on someone's
behalf. Recording a quote alone never promotes a job. Rerun the normal assessment
after acceptance; do not manually change the card decision or resume eligibility.
An acceptance does not submit an application or approve a particular application.

## Binding and expiry

The private `data/employer-evidence.json` store has `schema_version: 1` and an
`entries` list. Each entry retains its ID, normalized original job URL, original-ad
digest, field, exact quote, source reference, observation/recording/review timestamps,
reviewer, reason, current status and review history. Missing stores mean no evidence;
malformed stores fail explicitly.

URL normalization removes fragments and `utm_` tracking, preserves all other query
parameters, sorts them, normalizes host/scheme case and ignores a final slash. It
does not identify different openings at the same employer as one job. The ad digest
binds company, title, location, original description (or excerpt) and assessment
route. Retrieval timestamps, ranking scores and derived eligibility do not change
that digest. A changed original ad requires a new observation bound to the changed
ad. Reviewing an older record again does not change its binding.

Accepted evidence expires seven days after its source observation. Stale, expired,
unreviewed and rejected records never promote eligibility. The assessment includes
notes explaining same-job evidence that could not be used. The seven-day window is
a conservative local policy; an employer may change its answer sooner.

## Assessment boundaries

`assess_with_records(card, preferences, path_kind, records)` calls the original
eligibility assessment on copies with reviewed quotes appended. It returns attached
`verification_evidence` containing the exact used records' quotes, sources, reviewer,
IDs and timestamps, and `verification_notes` for stale or conflicting evidence.
The original card description and confirmed candidate facts remain unchanged.

Evidence is scoped to its recorded field. Relocation assistance cannot establish
visa sponsorship, and a sponsorship quote cannot establish remote-country permission.
An unknown relocation location can be supplied by consistent affirmative
`work_locations` quotes; a known original location is preserved. Contradictory or
unrecognized location evidence requires verification. A `remote_countries` quote is
used for the remote route, while hiring-location evidence is used for relocation.

An originally excluded job stays excluded. Explicit country locks, attendance
requirements and sponsorship denials cannot be erased by later positive wording.
Conflicting sponsorship or relocation signals produce exclusion or a verification
hold. The deterministic parser may not understand nuanced wording: accepted text
can still leave a job uncertain. A human must resolve that uncertainty rather than
force the parser into a positive result.

Before finalizing a team packet, `check_packet_evidence` verifies that every attached
record is still accepted, within its observation window, bound to the current job
and ad, and identical to the reviewed snapshot. It reassesses current eligibility
using all current records, so a later conflicting record or preference change also
blocks completion. Revocation, changed review, missing evidence, changed ad and
expiry require reassessment and a fresh packet. This protects the current local
store; it is not a cryptographic or concurrent multi-user audit service.

## Fictional verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_verification.py -v
```

These tests exercise recording without promotion, reviewed sponsorship, independent
relocation meaning, explicit denials, contradictions, URL/ad binding, expiry,
revocation, packet rechecks, preservation of original ads, and the local CLI. They
make no network requests and are not evidence of real employer confirmation or
the person's development acceptance.
