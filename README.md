![The agency: Sami and the team at work](docs/the-office.gif)

# job-search-agency

A local job-search assistant: find openings, explain eligibility and skill gaps,
prepare truthful resumes, then stop for the person's decision.

**Stable release:** [latest stable version](https://github.com/MohamedAliTrabelsiSE/job-search-agency/releases/latest)
— [what changed](CHANGELOG.md). Existing users should review the upgrade notes.

[GitHub Releases](https://github.com/MohamedAliTrabelsiSE/job-search-agency/releases)
· [v1 roadmap](docs/release-v1.md) · [v1 release notes](docs/release-v1-notes.md)

For v1.0.0, the maintainer completed manual review and approved v1 as stable, explicitly
waiving the planned external-user trial. The previous stable release is [v0.3.1](https://github.com/MohamedAliTrabelsiSE/job-search-agency/releases/tag/v0.3.1).

This project is in active development, and early-user feedback is welcome. It runs
locally and prepares application files; you review the full job ad, verify uncertain
eligibility, inspect the resume, and decide whether to apply. Nothing is submitted
automatically. Keep your personal files private.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/how-it-works-static.png">
  <img src="docs/how-it-works.gif" alt="A morning: talk to Sami, confirm your facts and preferences, run the selected team, assess eligibility and fit, draft and check, then stop for your review." width="1080">
</picture>

[View the static workflow story](docs/how-it-works-static.png).

Sami is your contact. Ida reads mail; Remy, Nico, Lina and Esme search; Theo ranks;
Maya writes and Marco independently reviews in team mode. The assistant host runs
actual separate agents; Python persists packets, checks fixed facts and renders
documents. The protocol works with Codex, Claude, Cursor, DeepSeek or another host
that can provide real independent agent contexts. It does not assume every client
has those tools. Python scout threads and the offline demo are ordinary code.

## Start

Python 3.11+, `python-docx`, `pypdf`, and LibreOffice or Microsoft Word for PDFs:

```powershell
pip install -r requirements.txt
python src/doctor.py
python -m unittest discover -s tests -p "test_*.py"
python src/demo.py --root tmp/demo
```

On Windows use `py -3`, or `.venv\Scripts\python.exe` if the launcher is unavailable.
The demo uses a fictional candidate and jobs. It makes no network requests, reads
no mail, and submits nothing. Add `--no-render` to test decisions without a PDF
converter. Use the [manual checks](docs/manual-testing.md) to verify your setup.
Contributors should complete them before merging or publishing changes.
[Implementation plan](docs/implementation-plan.md).

<details>
<summary>Setup checks and troubleshooting</summary>

`doctor.py` is read-only: it checks Python, dependencies, repository files, PDF
converter detection and profile confirmation without printing your personal facts.
It makes no network requests, opens no mailbox and starts no converter. Missing
onboarding or PDF support is a warning; the fictional `--no-render` demo can still
run. Setup errors exit with code 2. Use `--require-profile` to also require a valid,
confirmed profile, `--require-pdf` to require converter detection, or `--json` for
a structured report. Detected converters still need a rendered demo and page review.
For Word on Windows, install `pywin32` in the same Python environment as this project.

</details>

## Onboarding

Open the repo in your coding assistant and follow [AGENTS.md](AGENTS.md). It asks
for a general resume, reads back its facts for confirmation, then asks remote or
relocation preferences and work-right needs. Save these privately under `data/`.

Agents load the required [workflow stage references](docs/workflows/) when they
reach that stage and reuse confirmed, unchanged answers. The smaller entry rules
retain onboarding questions, tailored CVs and cover letters, independent review,
rendered-page inspection and your application decision. See the
[v1.0.1 token-efficiency notes](docs/release-v1.0.1.md) for measured scope.

```powershell
python src/profile.py show
python src/profile.py confirm --name "YOUR EXACT NAME"
python src/preview_cv.py
```

Confirmation is bound to the exact JSON contents. Changed facts/preferences require
another review. Existing files alone cannot start a search. `profile.py fresh-start`
archives profile/history without deleting earlier resumes. Never commit a real CV.

## A search

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/who-searches-static.png">
  <img src="docs/who-searches.gif" alt="Remote selects the worldwide scout, relocation selects matching regional scouts, and both combines the routes. Mail is optional." width="1080" loading="lazy">
</picture>

[Static guide: how preferences choose the scouts](docs/who-searches-static.png).

```powershell
python src/morning.py --skip-inbox
```

Omit `--skip-inbox` to let Ida read mail when `~/.dsh/smtp.txt` exists (address,
then app password). She never sends. New search artifacts live in
`data/runs/<run-id>/`; `data/latest-run.json` points to the processed run. The run
contains source health, pool, shortlist, reviews, summary and the file handoff.
Resumes live in `outbox/<run-id>/<company-role-job-id>/`.

The CLI defaults to **team** review: it exports `packet.json`/`team.json` per
eligible job and reports `awaiting_team`, without rendering final documents.
The host assistant then runs actual Theo → Maya → independent Marco agents using
the [agent-team workflow](skills/agent-team/SKILL.md). One Maya revision and a
Marco recheck are allowed. `src/team.py` records actual returned results, observed
provider/agent IDs and exact input/draft digests; it never launches a model itself.
See [commands and result schemas](docs/agent-team.md).

<details>
<summary>Team mode and the automated baseline</summary>

Use `--review-mode automated` explicitly for the Python baseline. Offline demos
also use that mode and report `ai_review: not_run`. Python API callers use
`run_workflow(..., review_mode='team')` to request packets; its backward-compatible
default is automated. No runtime needs a specific AI vendor SDK or model API key.
If actual independent agents cannot run, review remains pending. Manually typed
IDs or a checker pass are not evidence that an AI team ran.

</details>

Open the run's `thread.md` for the ranked handoff: full ad text, matched skills,
gaps, eligibility evidence, source failures, factual review and file links.
Jobs held for verification include specific unanswered questions and who should
review them. These questions also live in `verification_tasks` in the run's
`shortlist.json` and summary. They do not establish eligibility or change resume
facts; uncertain jobs still receive no application resume. Failed searches also
write a handoff and retain the previous successful-run pointer.

Reviewed employer replies can resolve unanswered eligibility questions through the
[employer evidence workflow](docs/employer-evidence.md). Records keep the original
ad, expire after seven days and are checked again before team finalization.
Use the [offline quality benchmark](docs/search-quality.md) to inspect separate
matching and factual error measures. Existing users can follow the
[versioned backup, upgrade and recovery guide](docs/data-formats.md).
The [v1 readiness record](docs/v1-readiness.md) separates observed checks from
the external trial and manual acceptance still needed before publication.

The search covers seed and runtime-discovered public Ashby, Lever and Greenhouse boards. It reports
healthy/failed boards and description-fetch failures. **No matches is not proof
that no jobs exist.** An all-source failure cannot replace the last successful run.

Eligibility separates permitted countries, visa sponsorship and relocation help.
Each conclusion has evidence; uncertainty stays visible. Technical matching shows
matched skills, missing required skills and experience evidence. Scores are
deterministic overlap heuristics, not probabilities or employer assessments.

| Decision | Result |
| --- | --- |
| recommended | Understood requirements, supported essential expertise, no extracted gaps, eligible location |
| stretch | Minor skill or bounded experience gap; essential expertise is supported |
| needs_verification | Eligibility, requirements or experience evidence is unresolved; no resume yet |
| excluded | Explicit incompatibility, substantial experience gap, missing essential expertise, or no technical overlap |

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/job-decisions-static.png">
  <img src="docs/job-decisions.gif" alt="The full job ad moves into assessment: country restrictions, essential expertise, required and preferred skills, and alternatives. Recommended or stretch jobs can get a resume; uncertain and excluded jobs do not." width="1080" loading="lazy">
</picture>

[Static guide: why a job is recommended, held, or excluded](docs/job-decisions-static.png).

Required, preferred and one-of alternatives retain section evidence. Preferred
skills never become mandatory just because they say "experience with". A two-year
candidate meets a two-year minimum, may stretch to three, and is excluded for
five/eight/twenty years. The default experience stretch permits at most one year
and requires at least two-thirds of the stated duration; customize
`matching_policy.max_experience_gap` and `matching_policy.min_experience_ratio`
in confirmed preferences. Scores include experience penalties. Technology overlap
alone cannot establish a recommendation when requirements are not understood.

All distinct job URLs stay available; multiple openings at one company can survive.
Legacy `roles.json` company exclusions remain supported. New application history
uses job URLs, so one duplicate opening need not suppress all future company jobs.

## Resumes

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/the-page-static.png">
  <img src="docs/the-page.gif" alt="The approved CV page fills with confirmed facts and highlights relevant claims. Current application skill and project selection is described below; PDF and DOCX have the same content." width="1080" loading="lazy">
</picture>

[Static guide: how the CV fills](docs/the-page-static.png).

The illustration shows how the page fills and continues. Application CVs now
select the requested skills and strongest matching projects, with a three-page
limit; the complete master profile stays private and intact.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/ats-loop-static.png">
  <img src="docs/ats-loop.gif" alt="Maya's draft moves to Marco for factual checks. Findings return once, Maya revises once, and Marco rechecks. Passing drafts render; remaining failures stay blocked." width="1080" loading="lazy">
</picture>

[Static guide: the factual review loop](docs/ats-loop-static.png).

The renderer fills `templates/professional.docx`. All roles, role bullets,
education and spoken languages stay. The general preview retains every project;
each application CV selects up to three strongest matching projects. Skills list
only confirmed requirements, preferred skills and alternatives requested by that
ad. Unrelated skills and projects stay in the master profile, not the application.
`cv_selection.json` records the selection and omissions. Application PDFs over
three pages are blocked for review without replacing previous files; text is
not shrunk and pages are not clipped. Automated bullets are copied from
confirmed facts and reordered; arbitrary rewrites require factual review.

Each eligible job gets its own resume and cover letter. Team mode waits for
Maya's writing and Marco's independent review before rendering the package.

<details>
<summary>Application files, claim sources and writing checks</summary>

Each job folder has `card.json`, `cv.json`, `ats.json`, `resume.pdf`, `resume.docx`,
and `resume.txt` when rendering succeeds. The PDF is the application file; DOCX is
the same content. Failed conversion preserves earlier successful files.

Each eligible recommended/stretch job also gets `cover_letter.json` with source
claim provenance and `cover_letter.pdf`, `cover_letter.docx`, `cover_letter.txt`
when rendering succeeds. The letter names that company and role, selects relevant
confirmed role/project claims, and keeps the confirmed work-right wording. It
does not invent company enthusiasm, metrics, experience or missing skills.
Unsupported edits are blocked; one regeneration and factual recheck are allowed.
That deterministic wording applies to automated baselines. In team mode Maya
writes natural overview/letter prose with exact claim references, and Marco must
independently review its meaning against the originals before finalization. A
canonical-template comparison is not used as the editorial reviewer.
Each folder also includes `writing_brief.json`, connecting the ad's responsibilities
to specific confirmed claims. The overview, leading bullets, project order and
letter evidence use this plan. Known source actions may gain a grammatical
first-person subject in the letter; source tense and factual content remain intact.
The CV retains every role bullet and every selected project's source bullet.
Generic skill overlap does not displace
examples about the actual work when such examples are available. Thin evidence
is reported as a writing limitation, not padded with invented details.
`ats.json` reports letter facts and letter PDF state separately from the resume.
Writing quality remains a separate editorial review; factual checks cannot certify
a natural tone or persuasive application.
The `--no-render` demo produces letter JSON/text but no PDFs or DOCX files.

</details>

To compare two different jobs against the same richer fictional profile:

```powershell
python src/demo.py --scenario personalization --root tmp/personalization-demo
```

The backend application emphasizes order processing and webhook reliability;
the frontend application emphasizes accessible onboarding and registration tests.
Use a new root when changing scenarios. This is a writing comparison with invented
employers/profile facts, not evidence about any person's experience or market fit.

`ats.json` reports factual checks, gaps and rendering separately. It does not
claim to reproduce an employer's ATS, guarantee selection, or replace visual PDF
inspection. Another layout requires a confirmed `template_override` preference.

## Sources

```powershell
python src/source_health.py
```

Source lists are under `config/sources/`. The committed
[validation snapshot](config/source-health.snapshot.json) records a dated public
endpoint check. Active boards can change or return zero jobs. Run the health check
again rather than assuming a snapshot proves current availability. All scout
requests share one eight-request limit. Fetches retry transient failures only.

Regions currently cover Germany/Austria, Netherlands/Belgium/Ireland and the
Nordics. For other selected relocation countries, Remy runs a wider relocation
route using the verified worldwide board pool plus imported boards assigned to
`relocation`. This enables assessment for those destinations; it does not establish
country-specific market coverage or resolve unknown country aliases.

### Discover employers beyond the seed list

The coding assistant uses its public web-search tool, then imports the result
URLs. The CLI does not scrape search engines or pretend to have a search service.

```powershell
python src/employers.py queries
# Assistant executes those searches and saves results privately.
python src/employers.py import --results tmp/public-search-results.json
python src/morning.py --skip-inbox
```

Input shape: `{"queries":["query"],"results":[{"url":"https://jobs.ashbyhq.com/company/job-id","query":"query","scouts":["worldwide"]}]}`.
Use `dach`, `benelux-ie` or `nordics` for relocation search results as appropriate.
Use `relocation` for selected destinations outside those regional groups.
The `queries` command also returns a `query_plan` with each query's intended
scout. It searches individual confirmed technologies, several role titles and
each selected country separately. Country queries include searches without visa
keywords so employers with unstated sponsorship policies remain visible for review.
Supported official ATS URLs are parsed, deduplicated and verified against their
public feeds. Imported boards live in private `data/employer-discovery.json`,
expire after seven days, and are merged at runtime without editing the seed list.
Each run reports `market_discovery` separately from board health. Without search
evidence, it explicitly reports **seed_only** coverage. Even expanded search is
not exhaustive. Unsupported/custom career hosts are reported for review.

The [source expansion snapshot](config/source-expansion.snapshot.json) records
the public API verification for the added WunderGraph and Zapier seeds. Listed-job
counts are dated observations, not suitable-job counts or permission to apply.

Posting age is separate from availability: each fetched ad is `observed_listed`,
not guaranteed accepting applications. Dates are recent/older/unknown. Default
`freshness_mode: prefer` retains older and undated listed jobs; `recent_only`
filters known older dates using `cutoff_days` while retaining unknown dates visibly.

## Application preparation and history

`src/applications.py --help` exposes local preflight and outcome recording. It
collects salary/currency, availability, education category and sponsorship needs,
checks previous job-level applications, and requires explicit approval before a
submitted outcome can be recorded. An observed result supplies evidence.

These commands do not submit anything. `src/send.py` deliberately refuses to send;
there is no LinkedIn client or auto-apply browser. See [safety](docs/safety.md).

## Development

Tests use fictional facts and injected public-API fixtures. CI runs logic tests
and the offline demo on Windows and Linux. Local PDF rendering and visual review
remain separate acceptance checks. Private JSON, SQLite history, outbox files and
temporary page images are gitignored.

The workflow story diagrams are generated from [the story renderer](tools/render_story_animations.py).
See [visual asset notes](docs/visuals.md) to regenerate it; Pillow is optional and
is not required to run the job-search pipeline.
Keep the office scene, dark/gold animations, static alternatives and reduced-motion
support when updating the documentation. The [release notes](docs/release-v1-notes.md)
includes the visual-preservation checks alongside functional acceptance.

Repo [skills](skills/job-research/SKILL.md) are routed by AGENTS.md; they are not
installed globally by this project. Keep [manual test results](docs/manual-testing.md)
under ignored `tmp/` and publish only after reviewing the diff for private data.

## Known limits

Country aliases, required-skill extraction and experience parsing are conservative
heuristics, not legal advice or semantic understanding. Unrecognized requirements
can be missed. Read the full ad and verify ambiguous eligibility with the employer.
The optional freshness filter uses source timestamps; Greenhouse timestamps mean
updated, not necessarily first published. Unknown geographic restrictions require
verification rather than permission. Mail classification and legacy company
exclusions can be coarse. Resume checks deliberately block unsupported rewrites.

MIT licence. Feedback: [issues](https://github.com/MohamedAliTrabelsiSE/job-search-agency/issues)
or [discussions](https://github.com/MohamedAliTrabelsiSE/job-search-agency/discussions).
