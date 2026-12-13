# v1.0.1 — Less repeated context, full application workflow

This patch changes instruction loading. It keeps the Python application, prompts,
team packets, templates, dependencies and data formats unchanged.

## Changes

- `AGENTS.md` routes each stage to required workflow instructions: onboarding,
  search/decisions, documents/review, applications and development/acceptance.
  All five original sections were moved verbatim, rather than summarized away.
- Claude and Cursor use the canonical entry point. This removes duplicate rules
  and stale Cursor guidance that conflicted with current eligibility and selective
  application-CV rules.
- Reuse confirmed answers while the profile revision is unchanged. Ask grouped
  questions for decision-critical missing/conflicting facts; changed facts or
  preferences still require confirmation. Silence is never an answer.
- Read a stage's references before acting. Independent Theo/Maya/Marco contexts
  still receive the complete original facts, preferences, ad and relevant drafts.
  Changed inputs still invalidate review. Full ads remain in private artifacts.
- A full application still includes assessment, a tailored CV and cover letter,
  independent critique, the permitted revision/recheck, guarded rendering, PDF
  text and page inspection, the file handoff and local application records.
  Missing eligibility, agents or checks remain pending/blocked. Nothing submits
  automatically, and a search-only request remains a search-only request.

## Context-size measurements

Compared with the v1.0.0 repository contents, with line endings normalized to LF:

| Always-loaded entry | Before words | After words | Before UTF-8 bytes | After UTF-8 bytes |
| --- | ---: | ---: | ---: | ---: |
| `AGENTS.md` | 1,131 | 398 | 8,350 | 2,952 |
| `CLAUDE.md` | 138 | 28 | 1,061 | 214 |
| Cursor `harness.mdc` | 359 | 24 | 2,227 | 191 |
| Total | 1,628 | 450 | 11,638 | 3,357 |

The three entry files together are 72.4% shorter by word count. Hosts may load
different subsets: Codex's `AGENTS.md` alone is 64.8% shorter by word count.
These are instruction-size measurements, not billed-token or latency benchmarks.
Stage references still cost context when read. Complete applications retain
their full evidence and review workload; savings vary with host, caching and task.

## Upgrade

Update code/instructions normally and restart or refresh your assistant's context.
No dependency or private-data migration is required. Keep `data/`, `outbox/`,
credentials and personal resumes private. Existing profile confirmation and
application history retain their existing validation rules. The README's office
scene, story animations, static alternatives and reduced-motion sources remain.

## Validation

- Local Windows/Python 3.12 validation: all 196 regression tests and all 24
  reviewed fictional quality cases passed, including the new routing checks.
- Setup diagnostics and the personalization no-render demo passed. The standard
  fictional workflow rendered two CVs and two cover letters through LibreOffice.
  All four one-page PDFs were visually inspected and their extracted text matched
  the DOCX body, including skill tables, after normalizing whitespace and bullet
  markers. The unverified relocation job received no application documents.
- All five deferred sections match the original `AGENTS.md` sections verbatim.
  README media references and the office-first order are unchanged; no existing
  binary asset, application module, prompt, template or dependency file changed.
- `git diff --check` passed. Remote CI and publication are verified separately;
  final results are recorded with the GitHub release.

The new context-routing tests check required stage references, confirmation,
full independent inputs, document/review gates, host pointers and a context budget.
The existing suite and reviewed quality benchmark retain their original expected
results. Fixture checks are not evidence that AI agents executed, an external-user
trial passed, or a live employer accepted an application.
