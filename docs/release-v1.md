# v1 release roadmap

The v1 promise: bring a resume, confirm preferences, find relevant openings,
understand gaps, and receive truthful application documents with explained decisions.
This roadmap extends docs/implementation-plan.md; it does not replace its safeguards.
The [release notes](release-v1-notes.md) and [changelog](../CHANGELOG.md) track
the stable v1.0.0 release. On 29 November 2026 the maintainer completed manual
review, accepted v1 as stable and waived the planned 3–5 external-user trial.
The milestone table preserves the original plan; the
[acceptance record](v1-readiness.md) records the final release decision.

## Milestones

| Milestone | Deliverables | Acceptance |
| --- | --- | --- |
| v0.4: setup and onboarding | Read-only setup report, guided next steps, private profile review, fictional first run | A new tester follows the instructions without editing internals; missing dependencies and unconfirmed profiles have actionable guidance |
| v0.5: search quality and explanations | Readable ranked handoff, full ads, source failures, specific verification questions, reviewed evaluation cases | Report false recommendations, missed suitable jobs, eligibility mistakes and unsupported claims separately; do not measure quality by source count |
| v0.6: documents and upgrades | Rendered multipage resume checks, conversion recovery, documented data formats and upgrade path from v0.3.1 | Inspected PDFs and matching DOCX content; upgrades retain history and confirmation rules; failed conversion preserves prior artifacts |
| v1.0.0-rc.1: external trial | Feature freeze and 3–5 testers with private acceptance records | First-run friction and blocking defects are recorded and resolved; no real candidate data in public reports |
| v1.0.0: stable release | Supported environments, upgrade/recovery instructions, release notes and reviewed release contents | Automated and manual acceptance complete; user approves merging/publishing |

The table records the original milestones. v1.0.0-rc.1 was published for testing;
v1.0.0 is accepted by the maintainer. The external trial was waived rather than
completed, so the release makes no external-user validation claim.

## Setup implementation

- Added `python src/doctor.py`: read-only dependency, repository, converter and
  confirmation checks, structured JSON, actionable next steps and strict modes.
- Diagnostics redact profile contents and do not confirm or change them.
- Added CLI regressions and a Windows/Linux CI setup check.
- Next: observe a new user's fictional demo and onboarding review, then address
  concrete friction before declaring v0.4 ready.

## Search handoff implementation

- The run's `thread.md` now lists ranked jobs, full source ads, fit evidence and
  gaps, source errors, discovery scope and links to generated job files.
- Each uncertain job has structured unanswered `verification_tasks`: sponsorship,
  permitted remote countries, hiring location, ambiguous requirements or candidate
  experience review. Questions retain ad context and never change the assessment.
- Factual review, its single revision/recheck, PDF state and application approval
  remain distinct. A failed search also writes an error handoff without replacing
  the last processed successful-run pointer.
- Regression checks use fictional profiles/ads and injected failures. The
  [reviewed 24-case evaluation](search-quality.md) is implemented; external
  first-user acceptance was waived by the maintainer for v1.0.0.

## Completed implementation for the remaining v1 work

- [Employer evidence](employer-evidence.md) has separate recording/review steps,
  ad binding, source quotes, seven-day expiry and current-packet rechecks.
  Original exclusions and contradictory evidence cannot silently become eligibility.
- The [reviewed fictional evaluation](search-quality.md) reports false
  recommendations, missed jobs, eligibility, selection and factual errors
  separately. Its 24 cases do not establish live market accuracy.
- [Storage versioning, verified snapshots and recovery](data-formats.md) preserve
  private profiles, confirmations, history and artifacts. Recovery uses a separate
  empty root; changed profile contents still require renewed confirmation.

## Application letters and wider discovery

- Every eligible recommended/stretch job now receives a cover letter alongside
  its resume. Source claims have exact provenance; unsupported edits are blocked
  and regenerate once before rechecking. Unknown eligibility blocks both documents.
- PDF/DOCX/text letters render separately through `src/render_cv.py`, using the
  approved template's page frame. Letter factual and PDF checks are reported
  independently. Failed conversion preserves prior letter outputs.
- Discovery queries cover individual confirmed technologies and each destination,
  with broad role-title alternatives and queries without mandatory sponsorship
  wording. Query plans include scout assignments for the assistant's search tool.
- Remy's wider relocation route covers selected destinations outside the regional
  scout groups using the verified board pool and runtime public-search imports.
  Country parsing and eligibility safeguards still apply; this is not exhaustive
  country or worldwide coverage.
- Added two public-search leads to the seed pool after public API verification;
  see `config/source-expansion.snapshot.json`. An accessible empty third feed was
  recorded but not added. This source check is separate from a candidate job search.

## Release gates

Team mode is provider-neutral host orchestration: actual Theo assessment, Maya
writing and separate Marco review precede rendering, with one revision/recheck.
The CLI defaults to pending team packets; automated demos remain explicitly
unreviewed. `docs/agent-team.md` defines stage results, observed provider/agent IDs,
input/draft hashes and failure behavior. These records are operator attestations,
not proof of execution. An actual Codex Theo/Maya/Marco run completed for two
fictional jobs, including one revision and independent recheck per job, followed
by rendering and visual inspection. See the [readiness record](v1-readiness.md).
Other-host execution remains unverified. The external-user release trial was
waived by the maintainer; it is not recorded as completed.

The current application-CV policy supersedes earlier complete-project application
examples: each job includes only confirmed requested skills and up to three strongest
matching projects, while the master/general CV retains the full inventory. The
summary names only selected projects. Exact roles, role bullets, selected-project
claims, education and languages stay intact. `cv_selection.json` explains omissions.
PDF publication enforces a maximum of three pages, preserving earlier artifacts
on overflow; long work histories may still need length review before applying.

Writing acceptance now includes the `personalization` fictional demo: the same
profile is applied to two different responsibilities. Review substantive evidence
selection, overview/bullet emphasis and natural prose separately from factual
checking. `writing_brief.json` records those connections and source limitations;
it is not a substitute for the user's editorial acceptance.

1. Run all logic regressions, setup checks and the isolated offline CLI demo.
2. Complete docs/manual-testing.md, including actual PDF conversion and visual
   inspection. Converter detection is not evidence of a successful render.
3. Check live source availability separately; disclose partial/failed boards and
   seed-only discovery. Healthy boards do not prove worldwide coverage.
4. Check upgrade/recovery behavior and review the diff and release contents for
   private files, credentials and generated candidate artifacts.
5. Record manual acceptance privately, then obtain the user's merge/publication
   decision. Do not tag or publish as a side effect of completing development.

Keep the local CLI, approved resume template, evidence-based decisions and manual
application handoff. Hosted services, additional layouts, broad ATS expansion and
autonomous submission are outside this release plan.
