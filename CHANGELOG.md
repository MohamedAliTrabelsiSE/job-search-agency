# Changelog

## v1.0.1 — 2026-12-13

- Reduce repeated agent context through required stage-specific workflow references
  and shared Claude/Cursor pointers; all original workflow sections are retained.
- Reuse unchanged confirmed answers while preserving questions, profile confirmation,
  tailored CV/cover-letter generation, independent review and document quality gates.
- Add workflow-routing regressions and measured instruction-size release notes.
- Application code, prompts, templates, dependencies and private data formats are
  unchanged. No automatic application submission is added. See
  [release notes](docs/release-v1.0.1.md) for scope and upgrade guidance.

## [v1.0.0](https://github.com/MohamedAliTrabelsiSE/job-search-agency/releases/tag/v1.0.0) — 2026-11-29

### Stable release

- Promote the reviewed v1.0.0-rc.1 implementation to stable after the maintainer's
  manual review and explicit acceptance. The maintainer waived the planned
  3–5 external-user trial; no external-user validation is claimed.
- Update release links, acceptance records and documentation. Application code,
  templates, dependencies and README artwork are unchanged from the candidate.
- Windows and Linux CI passed for the candidate. Stable-commit CI is checked
  again before publication.

## [v1.0.0-rc.1](https://github.com/MohamedAliTrabelsiSE/job-search-agency/releases/tag/v1.0.0-rc.1) — 2026-11-29

Public release candidate for testing the v1 workflow. See the
[release notes](docs/release-v1-notes.md) and [roadmap](docs/release-v1.md)
for changes and remaining stable-release acceptance. The external-user trial
is pending; this is not the stable v1.0.0 release.

### Added

- Read-only setup diagnostics, clearer ranked job handoffs and actionable
  verification questions with source context.
- Job-specific cover letters in PDF/DOCX/text, source-claim provenance, and a
  richer fictional personalization demo.
- Provider-neutral Theo/Maya/independent Marco team packets, observed agent/provider
  records, exact-input/draft review binding, one revision/recheck and guarded finalization.
- Broader individual-technology/country discovery queries, a wider relocation
  route and two additional public-API-verified employer boards.
- Reviewed 24-case fictional quality benchmark with separate error measures.
- Versioned private storage, verified snapshots, v0.3.1 upgrade and separate-root
  recovery commands, preserving confirmation and application history.
- Reviewed employer eligibility evidence with exact source quotes, ad binding,
  expiry and revoked/contradictory evidence checks before team finalization.

### Changed

- The morning CLI defaults to pending team review; explicit automated mode and
  offline demos remain Python baselines and never imply an AI review ran.
- Application CVs select confirmed skills requested by the specific ad and up to
  three strongest matching projects. The complete master profile stays intact.
- Application PDFs over three pages are blocked; failed package conversion keeps
  previous successful artifacts. Factual, AI, writing, render and visual checks
  remain separate from application approval.
- Preserve the original office scene, dark/gold animations, diagrams, static views
  and reduced-motion support while making the current workflow easier to read.

### Release status

- An actual independent Codex team completed two fictional job packages with a
  single revision/recheck each. Both CVs and letters rendered as single-page PDFs;
  every page was inspected and DOCX/PDF text compared.
- See the [readiness record](docs/v1-readiness.md) for final verification and
  remaining external-user/manual acceptance. Local checks do not complete that trial.
- No sender, automatic submission client, hosted model service, or publication
  step is introduced. Stable v1 acceptance remains pending the external trial.

## [v0.3.1](https://github.com/MohamedAliTrabelsiSE/job-search-agency/releases/tag/v0.3.1) — 2026-11-25

An early public release for feedback. Includes the complete v0.3.0 workflow plus
the README improvements below; application behavior is unchanged from v0.3.0.

### Changed

- Keep the original office animation as the first thing visitors see.
- Restore dark/gold story diagrams: document handoffs, CV filling and continuation,
  factual review, job decisions, and the original remote/relocate/both selector.
- Update animation wording to reflect confirmation, eligibility and expertise
  checks, one revision/recheck, blocked output, and matching PDF/DOCX content.
- Add static alternatives and optional reproducible artwork tooling.
- Explain early-public-release expectations: local operation, private candidate
  files, manual review, and no automatic application submission.

### Upgrade and validation

- From v0.3.0: no profile or history migration; update the checkout or download
  this release to receive the current README and animations.
- From v0.2.0: follow the v0.3.0 upgrade instructions below, including review and
  confirmation of private facts/preferences.
- Automated tests and the offline demo cover logic; PDF layout inspection and
  review of real job eligibility remain separate checks.

[Compare v0.3.0…v0.3.1](https://github.com/MohamedAliTrabelsiSE/job-search-agency/compare/v0.3.0...v0.3.1)

## [v0.3.0](https://github.com/MohamedAliTrabelsiSE/job-search-agency/releases/tag/v0.3.0) — 2026-11-25

### Added

- Profile confirmation tied to the exact facts and preferences, plus an archival
  fresh-start command.
- Separate run folders, source health, quoted eligibility evidence, technical
  gaps, and recommended/stretch/needs_verification/excluded decisions.
- Search-tool-assisted discovery of employers beyond the preset public boards,
  with verified feeds, expiring private caches, and explicit coverage limits.
- Local application preflight and job-level outcome history, operational skills,
  an offline fictional demo, and manual acceptance instructions.
- 105 automated regression tests and Windows/Linux CI for tests and the offline
  workflow demo.

### Changed

- Preserve full job descriptions, requirement sections, preferred skills, and
  one-of alternatives. Shared technologies alone do not establish suitability.
- Essential expertise gaps and substantial experience shortfalls exclude jobs.
  Default experience stretch is at most one year with at least two-thirds of the
  required duration; shortfalls also reduce the score.
- Keep distinct openings at the same company. Retain older and undated listed
  jobs by default, labeling freshness separately from observed availability.
- Share one eight-request budget across scouts and report partial/failed searches.
- Preserve confirmed resume claims and earlier successful artifacts if rendering
  fails. Unknown eligibility receives no application resume.

### Fixed

- Confirmed remote sponsorship statements no longer fail a blanket `visa` check.
- Explicit country/region restrictions and exceptions override worldwide labels;
  company headquarters and negated office wording are assessed in context.
- Later alternatives cannot erase earlier mandatory requirements. Mixed required
  and preferred clauses retain their individual meaning.
- Decimal experience, ranges, and wording such as “20 years in backend
  development” retain their duration. Optional experience is not a minimum.
- Negative candidate statements cannot establish skills or essential expertise.
- Relevant Web/Node.js titles survive early filtering, and “Internal Tools” is
  not mistaken for an internship.

### Upgrading from v0.2.0

1. Install dependencies with `python -m pip install -r requirements.txt`.
2. Review your private facts/preferences with `python src/profile.py show`, then
   confirm that exact revision with `python src/profile.py confirm --name "YOUR EXACT NAME"`.
   Existing files alone no longer authorize a search. Do not confirm facts you
   have not reviewed.
3. Run `python src/demo.py --root tmp/upgrade-check --no-render` for an offline
   decision check, then follow [manual testing](docs/manual-testing.md) for PDFs.

Private profiles, previous resumes, and legacy company exclusions stay local.
Submission remains disabled: this release adds no mail sender, LinkedIn client,
or automatic application submission. Eligibility and requirement extraction remain
heuristic; review the complete ad and verify uncertain conditions.

## [v0.2.0](https://github.com/MohamedAliTrabelsiSE/job-search-agency/releases/tag/v0.2.0) — 2026-11-24

- Resume-first onboarding, job discovery and ranking, and per-job resume drafts.
- Stop for the person's decision; no email sending or automatic applications.

[Compare v0.2.0…v0.3.0](https://github.com/MohamedAliTrabelsiSE/job-search-agency/compare/v0.2.0...v0.3.0)
