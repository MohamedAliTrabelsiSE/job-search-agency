# Manual checks: verify an installation or review a change

Run from the repository root in PowerShell. Use `.venv\Scripts\python.exe`
if `py -3` is unavailable. The fictional demo uses `tmp/`, reads no mail,
makes no network requests, and cannot submit an application.

## 1. Check the branch and automated tests

```powershell
git branch --show-current
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_*.py"
```

For a v0.3.1 installation, use `master` or the `v0.3.1` release tag. For a proposed
change, use the development branch under review. A tag checkout has no current
branch name. Tests must pass in either case.
CI runs on Windows and Linux; remote CI results are not implied by a local run.
Contributors must resolve failures before merging or publishing a change.

For the latest assessment fixes, run this focused check as well:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_adversarial.py" -v
```

Expected: every case passes. The fictional cases verify that country exceptions
stop rendering, company headquarters do not restrict applicants, negated office
wording does not hide actual attendance requirements, independent skill clauses
keep their meaning, decimals and experience ranges retain their values, and
negative skill statements cannot establish expertise.

## 2. Exercise the complete fictional workflow

Before the demo, run `python src/doctor.py --root tmp/setup-check` (use the same
Python environment as the demo). Expect missing onboarding to be a warning,
not an installation failure. It must not create that root or print personal facts.
`--require-profile` must exit 2 for an empty root. Missing dependencies are errors
with install instructions; missing PDF support still permits `--no-render`.
`--require-pdf` checks detection only: inspect actual output below separately.

```powershell
.\.venv\Scripts\python.exe -X utf8 src/demo.py --root tmp/my-demo
```

Needs LibreOffice or Microsoft Word for PDF conversion. For decision checks
without a converter, add `--no-render`; that intentionally produces no PDF.

Open `tmp/my-demo/data/latest-run.json`, then the referenced run directory.
Check `summary.json`, `shortlist.json`, `source-health.json`, `reviews.json`,
and `thread.md`.

Expected:

- Coverage is **partial**: two healthy boards and one deliberately failed board.
- Three shortlisted jobs: recommended TypeScript, stretch Go, uncertain relocation.
- Two separate job folders at the same fictional company.
- Go is listed as a missing required skill and never appears as your skill.
- The relocation job offers assistance but has **unknown** visa sponsorship;
  no resume is generated for that job.
- Canada-only remote work is excluded for the fictional candidate in Egypt.
- Every PDF retains the fictional candidate's role, project and languages.
- `ats.json` distinguishes factual checks from PDF rendering and visual review.

Open the run's `thread.md`. Expect TypeScript first, Go second, and the relocation
job third, with all three original posting links and full ad text. Both generated
job folders and their files must be linked. Go remains a visible missing skill.
The relocation question must ask about work-visa sponsorship, quote the relocation
support context, and show no application resume. Confirm coverage shows two
healthy boards, one failed board and the fictional error. Fixture discovery must
not be described as a live market search. With `--no-render`, PDFs are not checked.

For automated failure-path checks, run
`python -m unittest discover -s tests -p test_handoff.py`. These use fictional
boards and injected converter failures to verify that failed searches get an
error handoff without replacing the previous run pointer, and failed conversion
does not appear as PDF success. No live board calls are needed for these checks.

Open both PDFs and DOCX files. Check readability, no clipping/overlap, correct
contacts, same content, clickable contact links, and sensible pagination. Long
resumes can continue to another page; the approved layout stays unchanged.

Each of the two generated folders must also contain `cover_letter.json` and
`cover_letter.txt`. With rendering enabled, open `cover_letter.pdf` and
`cover_letter.docx` too: confirm the exact company/role, supported source claims,
work-right statement, readable page flow and matching contents. Go may appear in
the target role's title; the candidate must never claim Go experience. The
uncertain relocation job must have neither a resume nor a cover letter.
Inspect `ats.json`: cover-letter facts and PDF state are independent fields.
Run `python -m unittest discover -s tests -p test_cover_letter.py` for fictional
claim-tampering and conversion-failure safeguards.

Run `demo.py --scenario personalization --root tmp/personalization-review` to
review specificity using a richer fictional profile. Compare both letters and
CVs against their full ads and `writing_brief.json`. Expect API/transaction/retry
evidence for the backend job, accessibility/onboarding/Playwright evidence for the
frontend job, different overviews and leading bullets, and every original role
and role bullet in both CVs. Only Order Relay should appear as a backend project;
only Signup Studio should appear as a frontend project. Each selected project's
original bullets must remain. The frontend letter must not select an unrelated
API example solely because TypeScript overlaps. No source achievement may change
tense, outcome or tool. Thin supporting evidence must be disclosed. Give a separate
pass/fail on writing specificity, repetition and tone: a factual pass is not your
acceptance of the prose.

Check `cv_selection.json` for omitted skills/projects. The frontend skills should
be React, TypeScript and Playwright; the backend skills should reflect its API,
TypeScript, Node.js and PostgreSQL requests. Unrequested skills must be absent,
and requested optional skills appear only when confirmed. Check the general preview
still has both projects and the complete skill inventory. Application PDFs must
have at most three pages. `test_cv_selection.py` verifies the three/four-page
boundary and that oversized conversion preserves previous files. A length failure
requires review; it must not be presented as a complete application package.

For wider discovery, review `employers.py queries` on a confirmed disposable
profile. Each technology and destination must have separate searches. A France
destination should select Remy's `relocation` route and use relocation rules;
remote interest alone must still select only `worldwide`. Public-search result
imports for that route use `scouts: ["relocation"]`. No market coverage or visa
conclusion follows from a generated query or successful source response.

## 3. Verify safeguards with disposable data

In `tmp/my-demo/data/preferences.json`, change the current country. Run:

```powershell
.\.venv\Scripts\python.exe -X utf8 src/morning.py --root tmp/my-demo --fixture tests/fixtures/scout-reports.json --no-render
```

Expected: the changed profile is unconfirmed and the run stops before searching.
Use a new demo root for the next check; the demo refuses to overwrite a changed
profile. You can inspect and confirm a disposable revision using:

```powershell
.\.venv\Scripts\python.exe -X utf8 src/profile.py --root tmp/my-demo show
.\.venv\Scripts\python.exe -X utf8 src/profile.py --root tmp/my-demo confirm --name "Ada Okonkwo"
```

For an archived fresh start, use `profile.py --root tmp/my-demo fresh-start`.
Expected: profile/history are archived, never deleted, and searches stop until
new onboarding is confirmed. Existing outbox artifacts remain available.

## 4. Optional live source check

```powershell
.\.venv\Scripts\python.exe -X utf8 src/source_health.py
```

This contacts public posting APIs only. Open `data/source-health.json`.
Availability may change: failures must be explicit, never interpreted as no jobs.
The committed source snapshot is dated evidence, not a permanent guarantee.

## 5. Optional real-profile search

Review `profile.py show` privately. Confirm only after the displayed facts and
preferences are correct, using `profile.py confirm --name "YOUR EXACT NAME"`.
Existing private JSON is preserved; this is a deliberate one-time migration gate.

Run `morning.py --skip-inbox` to test live searching without reading mail. Omit
that flag only when you want Ida to read the configured mailbox. No command sends
mail or submits applications. Inspect eligibility evidence and fit gaps yourself.

Legacy `roles.json` company exclusions still apply conservatively. New application
tracking is per job. Do not erase old exclusions automatically to inflate results.

## 6. Test application preflight locally

Copy `config/application_answers.example.json` under `tmp/` and review its values.
It contains `gross_annual_salary`, `currency`,
`availability`, `education_category`, and `visa_sponsorship_required`. Use a
fictional `card.json` from the demo and the same `--root tmp/my-demo`:

```powershell
.\.venv\Scripts\python.exe -X utf8 src/applications.py --root tmp/my-demo --card "PATH/TO/card.json" prepare --answers "PATH/TO/answers.json"
.\.venv\Scripts\python.exe -X utf8 src/applications.py --root tmp/my-demo --card "PATH/TO/card.json" record --status duplicate_blocked --evidence "Fictional duplicate notice for acceptance testing"
```

Repeat `prepare`: it must report the previous duplicate and refuse readiness.
Another job at the same company must remain available. These commands only record
local state. Do not record a real submission without observed employer evidence.

## Acceptance record

### Actual agent team versus automated baseline

Run the confirmed fictional profile with `morning.py --root ROOT --fixture
tests/fixtures/personalization.json --skip-inbox --review-mode team`. Expect
`awaiting_team`, two pending packets, no final generated PDFs and no invented
agent events. Follow `docs/agent-team.md` through real host tools when available.
Verify provider/agent IDs, original input hashes, exact reviewed draft hashes,
Marco findings, one Maya revision and the recheck. Missing/unavailable agents must
remain pending. The offline `test_team.py` tests use simulated result records;
passing them does not demonstrate that a model ran.

Try a stale review after changing the draft/ad, the writer's ID as reviewer ID,
and a second revision in disposable data: each must be rejected. A letter
conversion failure must preserve the whole previous CV/letter package. Confirm
no-render finalization and actual PDF/visual review are reported separately.

### Suitability and coverage corrections

Run the focused regressions as well as the full suite:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p test_assessment.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p test_employers.py
```

Check these expected behaviors in your next real-profile run:

- Two years versus 2/3/5/8/20 years yields meets/stretch/excluded/excluded/excluded.
  Stretch has an experience penalty and an explanation, not the same score.
- Nice-to-have Go is preferred. Go-or-Python is one choice, not both mandatory.
  Multiple-choice lists and explicit parentheses retain other required skills.
- Essential Linux/networking/cloud gaps do not become recommendations from Python
  overlap. Unknown mandatory platforms/cardinality go to verification.
- Brazil-only, North America-only and in-person roles do not pass remote eligibility
  for Tunisia. Unsupported locations stay uncertain despite worldwide marketing.
- Web Engineer, Node.js Developer and Internal Tools reach assessment; internships
  retain their explicit seniority classification.
- Older and undated listed ads remain visible, with freshness/availability labels.
  To test strict freshness, set `freshness_mode: recent_only` in the relevant rules;
  unknown dates stay visible and known older dates are filtered. Restore `prefer`.

For expanded coverage, have the assistant execute `employers.py queries` using its
public search tool, save the README result schema privately, then import with
`employers.py import --results PATH`. Use `--root tmp/my-demo` for a fictional profile.
Inspect private `data/employer-discovery.json` and the run's `market_discovery`:
new boards must be verified, URLs deduplicated and failed/unsupported hosts shown.
Without search results, the report must say seed_only. Adding seed tokens alone
is not employer discovery. Expanded results still do not cover the entire market.

### Record your decision

Before release acceptance, run the [reviewed quality benchmark](search-quality.md),
the [upgrade/recovery rehearsal](data-formats.md) with disposable copies, and the
[employer-evidence workflow](employer-evidence.md) with fictional evidence.
An unreviewed reply must not resolve eligibility. An accepted reply may resolve
an unknown field, but a contradictory, expired or revoked reply must block the
current packet. Confirm that narrower hiring-country evidence stays restrictive.
Recover into a separate empty root and compare profile confirmation and history;
never test recovery over the person's active installation.

Use [v1 readiness](v1-readiness.md) to distinguish the agent-operated checks from
the originally planned 3–5 external-user trial. For v1.0.0 the maintainer explicitly
waived that trial after manual review and accepted the release as stable. No
external-user testing is claimed. Record future tester observations as they occur.

Review the README and release draft visually before publication. The office scene
must remain first; all six active GIFs, five static companions, reduced-motion
sources and direct static links must remain available. Expand each technical
details block. Review the asset/reference diff against the accepted base: text-only
documentation updates should leave the existing image bytes unchanged. Follow
`docs/visuals.md` for intentional artwork updates. Confirm `CHANGELOG.md` and the
draft release notes describe unreleased work without replacing the published
release/version links prematurely.

Save your results in `tmp/user-acceptance.md`: date, branch/commit, commands,
pass/fail for each section, PDF observations and any surprises. Keep real candidate
data out of issues, screenshots shared publicly, and commits.

Merge/publish only after your manual checks pass, the branch diff is reviewed,
and the published artifact contains no private data. The agent does not merge,
push, or publish as part of this task.
