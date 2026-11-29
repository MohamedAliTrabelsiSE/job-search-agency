---
name: agent-team
description: Coordinate actual Theo, Maya and independent Marco agents for application assessment, writing and review in the current assistant host.
---

# Application agent team

Use this workflow when preparing AI-reviewed job applications. Sami coordinates;
the Python CLI persists and checks artifacts. Read `docs/agent-team.md` for the
command workflow and the boundary between agent execution and recorded provenance.

1. Verify confirmed onboarding and prepare this run's job packet with `src/team.py`.
   Use the original facts, preferences, complete ad and selected CV content. Keep
   private input and output files in ignored run/outbox/tmp directories.
2. Use the host's real agent/sub-agent tools to run Theo with the originals,
   `prompts/rank.md` and `prompts/theo.md`. Require
   quoted job priorities, candidate evidence, gaps and eligibility uncertainty.
   Record Theo's returned assessment with the observed provider and agent identifier. A
   recommendation cannot erase an explicit restriction or an essential gap.
3. Spawn Maya with those originals, Theo's assessment, selected CV and
   `prompts/writer.md`. Give her ownership of the draft result only. She may edit
   the CV overview and letter paragraphs; fixed source fields and selection remain
   intact. Record her actual result and identifier before review starts.
4. Spawn a different Marco agent. Supply the original packet and exact Maya draft,
   plus `prompts/ats.md` and `prompts/marco.md`; he must inspect sources himself. Require findings for
   factual claims, job relevance, natural wording, repetition and ATS readability.
   Record his observed identifier and returned findings, including an explicit
   decision about the exact draft. Only a genuine independent review may clear it.
5. If Marco returns findings, give that report to the same Maya once. Record one
   revised draft, then have the same independent Marco recheck it. Remaining
   findings block finalization; report them instead of starting a second rewrite.
6. Run team finalization only after the final draft is approved. Python checks the
   current inputs/review binding, immutable facts, selection and eligibility before
   rendering through `src/render_cv.py`. Inspect extracted text and every rendered
   page separately, including the CV's three-page limit.
7. Report stage execution, provider/agent identifiers, first findings, revision count, final
   findings, mechanical checks, rendering and visual observations separately.
   Application submission still requires the person's specific-card approval.

Independent jobs can proceed in parallel. Within one job, assessment precedes
writing, and review reads the completed draft. Coordinate file ownership so agents
never race to overwrite the same draft or confirmed profile. Agents own only their
stage result JSON, not the confirmed profile, `team.json` or each other's files.
The host may be Codex, Claude, Cursor, DeepSeek or another assistant. Use its
available independent-context tools; names alone do not establish that a particular
host supports sub-agents. If independent execution
is unavailable, leave team review pending and explain that limitation; automated
mode remains available only as a clearly labeled baseline.
