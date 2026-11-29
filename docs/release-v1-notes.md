# v1.0.0-rc.1 release notes

**Public release candidate — 29 November 2026.** This prerelease makes the v1
updates available for testing. The planned external-user trial and manual stable
acceptance remain pending. The previous stable release is
[v0.3.1](https://github.com/MohamedAliTrabelsiSE/job-search-agency/releases/tag/v0.3.1).

## What changed

- **An actual application team:** Theo assesses the original ad and facts, Maya
  writes, and a separate Marco agent reviews. One Maya revision and Marco recheck
  are allowed. Missing agents/reviews stay pending.
- **A CV for the specific job:** list confirmed requested skills, select up to
  three matching projects, retain source-backed work history and enforce a maximum
  of three PDF pages. The complete master profile stays private and intact.
- **A companion cover letter:** preserve factual source references while supporting
  natural host-agent prose and an independent editorial review.
- **Broader discovery:** search individual technologies and selected countries,
  including relocation destinations outside the regional groups. New source
  verification is dated evidence, not a guarantee of relevant jobs or coverage.
- **A clearer first run and handoff:** read-only setup checks, ranked job summaries,
  explicit source failures and concrete verification questions.
- **The same visual identity:** keep the office scene, dark/gold story animations,
  diagrams, static alternatives and reduced-motion support in the README.

The protocol is host-neutral. Codex, Claude, Cursor, DeepSeek or another assistant
can coordinate it where real independent contexts are available. Python does not
launch models or verify that a supplied agent ID represents actual execution.

## Important behavior changes from v0.3.1

The morning CLI defaults to team mode. It prepares private packets and returns
`awaiting_team` before final rendering; the host assistant must then execute the
[team workflow](agent-team.md). `--review-mode automated` explicitly requests the
Python baseline. Offline demos run that baseline and report AI review as not run.

Review approval is bound to the exact profile, ad and draft. A changed input or
draft invalidates the old review. Claim references aid review; they do not prove
free prose true. Factual checking, independent AI review, writing quality, PDF
generation and visual inspection remain distinct outcomes. No check supplies an
employer ATS score or permission to submit an application.

## Try this release

Use Python 3.11+ and install the current dependencies, including `pypdf` for the
CV page-count check. PDF generation also needs LibreOffice or supported Word setup.

```powershell
python -m pip install -r requirements.txt
python src/doctor.py
python -m unittest discover -s tests -p "test_*.py"
python src/demo.py --root tmp/release-demo --no-render
python src/demo.py --scenario personalization --root tmp/release-personalization
```

Both demos use fictional data, read no mail, submit nothing, and launch no AI
agents. The second requires PDF conversion and a separate page inspection. Keep
real resumes, profiles, mail, history, previews and acceptance records private.

## Upgrade review

Before using a development checkout with real data, keep private copies of the
existing `data/` and `outbox/` directories, install the updated dependencies and
run the fictional demos. Review `profile.py show` privately; confirm only facts and
preferences the person has actually reviewed. Follow the
[storage and recovery guide](data-formats.md) for version checks, verified
snapshots, upgrade and recovery into a separate empty root. Changed profiles still
need renewed confirmation. The [readiness record](v1-readiness.md) separates
observed engineering checks from external/manual release acceptance.

## Before stable v1 publication

- Inspect the completed two-job Codex Theo/Maya/Marco rehearsal and its exact
  records. Pending packets and automated demos do not represent an AI review.
- Complete the [manual checks](manual-testing.md), including user acceptance of
  setup, writing specificity, PDF layout, the three-page gate and conversion recovery.
- Review the 24-case quality evaluation and upgrade/recovery evidence; conduct
  the planned 3–5 external-user trial and resolve blocking findings.
- Run the final automated checks and inspect current CI results for the chosen
  release commit; earlier local results are not evidence for a later commit.
- Verify all README animation/static references, reduced-motion sources and asset
  diffs using [the visual guide](visuals.md). Preserve the original visual story.
- Review the release contents and branch diff for private data and credentials.
- Confirm the final scope/version and obtain manual acceptance before merging,
  tagging or publishing the release.

Use the [v1 roadmap](release-v1.md) and [changelog](../CHANGELOG.md) as
the scope references. Application submission remains a separate, specific-card
approval; the repository includes no sender or auto-apply client.
