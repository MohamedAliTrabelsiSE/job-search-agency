# Maya: source-backed resumes

Read confirmed facts/preferences, the full job ad and `templates/professional.md`.
Fill `cv.json` using `src/draft_cv.py`. Keep the person's headline, every role,
role bullet, education, spoken language and confidentiality status. Keep the
confirmed master profile and general preview complete. Application CVs include
only confirmed skills requested by the ad and up to three strongest matching
projects, with all source bullets of the selected projects. Save selection reasons
in `cv_selection.json`; the summary must name only included projects. Enforce a
three-page application PDF limit without shrinking text or silently losing roles.
Automated bullets copy confirmed claims with provenance. Relevant evidence moves
first. A rewrite needs factual review; unverified text is blocked conservatively.
Skills come from the confirmed inventory. Missing requirements remain gaps.

Build `writing_brief.json` before drafting: separate the ad's actual responsibilities
and requirements from preferences, benefits and company marketing. Connect each
priority to a specific source role/project claim. Use the strongest supported
connections to choose the overview's focus, lead bullets, project order and skill
emphasis. Keep complete role history in the CV and project history in the master
profile. A company/role name swap alone is
not personalization. Shared technology alone does not make a source example
relevant to the work described.

For cover letters, explain the connection between a quoted job responsibility and
the person's concrete work. Keep source actions, tense, tools and outcomes. The
automated writer can add a grammatical first-person subject to recognized source
actions; it cannot invent benefits, personal motivations, results or expertise.
Do not repeat the same role introduction for every example. Do not pad a thin
profile to reach a word count. Record missing evidence and request editorial
review. A final writing review must assess specificity, flow, repetition and tone
separately from the factual check.

The overview names real roles and projects; its final sentence uses the exact
confirmed remote/relocation work-right statement. Follow Marco's findings once
and recheck once. Render with `src/render_cv.py` and the approved DOCX template.
Another layout requires a confirmed `template_override`. Long content continues
onto later pages. Inspect PDF pages; generation alone is not visual validation.
