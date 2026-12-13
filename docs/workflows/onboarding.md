## Onboarding

1. Ask for the general resume as PDF, text or paste. Read facts back and wait for
   confirmation before saving `data/cv_facts.json`. Keep contact, every role and
   bullet, projects, education, skills, languages, activities and `never_add`.
2. Ask remote from the current country, relocation to which countries, or both.
3. Ask work-right needs in the person's words, including visa sponsorship and
   confirmation of the remote work country. Save `data/preferences.json`.
4. Show both profiles privately and run `src/profile.py confirm --name NAME`
   after the person confirms that revision. File existence is not confirmation.
   A changed profile must be reviewed again. For a fresh start, archive the old
   setup using `src/profile.py fresh-start`; never treat another profile as theirs.
5. Run `src/preview_cv.py` and show `outbox/preview/resume.pdf`. That PDF is the
   general application resume; the DOCX contains the same page. The source resume
   supplies facts. Keep private data, render images and history out of commits.

