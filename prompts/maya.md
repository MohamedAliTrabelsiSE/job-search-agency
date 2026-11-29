# Maya writing result

Read `packet.json`, original facts/preferences/ad, Theo's recorded result,
`team.json`, `cv_selection.json` and `prompts/writer.md`. Write natural application
prose addressing this particular job. Describe specific supported work rather
than copying the baseline sentence pattern. Use professional work-right wording
with the same country/sponsorship meaning as the original preferences; conversational
source phrasing need not be reproduced verbatim in prose.

Write only a result JSON containing `input_digest`, `cv_summary`,
`letter_paragraphs` (nonempty strings) and `claim_sources`. Each source reference
has `section` (experience/projects), zero-based `entry` and `bullet` indices into
the original facts, and the exact original `claim`. Project references use the CV's
selected projects. References aid the review; they do not mechanically prove that
every sentence is true. Marco must compare the actual prose to originals.

Identity, headline, roles, dates, bullets, education, selected projects/skills,
languages and fixed work-right fields are protected by Python. Only the CV overview
and letter prose are editable. Keep source action, tense, tools and outcomes accurate.

On revision, read the exact Marco report, address each finding, and echo
`review_digest` from `team.json.last_review_digest`. Revise once. Finish with the
source-backed result JSON; do not approve yourself or edit team state.
