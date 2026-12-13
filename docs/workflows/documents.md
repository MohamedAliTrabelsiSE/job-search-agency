## Resume and handoff

For recommended/stretch jobs, complete the agent-team workflow before final
rendering. Theo reads the original facts, preferences and full ad; Maya writes
from that evidence; a different Marco agent independently reviews the exact draft
against those originals. Follow `prompts/rank.md`, `prompts/writer.md`, then
`prompts/ats.md`. Record actual agent identifiers, findings and the revision loop.
An absent agent or missing review is pending, never a pass.

Maya may personalize the CV overview and cover-letter paragraphs through the team
draft. Source role/project bullets and all other fixed fields remain unchanged.
Review approval must cover the exact profile, ad and final draft; changed inputs
require renewed review. Automated bullets copy source claims with provenance.
Unverified rewrites remain blocked.
Keep the confirmed master profile and general preview complete. For each job's
application CV, list only confirmed skills requested in the ad (required,
preferred or alternatives) and up to three strongest matching projects. Retain
every role and role bullet, every selected project's source bullets, education
and spoken languages. Save selection/omission reasons in `cv_selection.json`.
Application PDFs must be at most three pages; block oversized outputs for review
without replacing successful files. A passing factual check is not
an ATS vendor score, a PDF layout review, or permission to submit.

Render only with `src/render_cv.py`, using `templates/professional.docx` and its
map `templates/professional.md`. Long facts continue onto later pages. Another
layout requires the person's explicit request, confirmation, and their words saved
as `template_override` in preferences. Preserve the previous successful artifacts
if conversion fails. Inspect rendered pages before handing them to the person.

Show every generated job folder best first, and all jobs needing verification.
The run's `thread.md` lists files and the Marco-to-Maya revision loop. Report source,
eligibility, factual and rendering limitations without calling them a single pass.

