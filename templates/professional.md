# Locked resume shape

This is the map of `templates/professional.docx`. Fill `cv.json`, then run `src/render_cv.py`. Do not turn this file into the resume, and do not copy the sample words below.

The name is on the first sheet only. Later sheets do not repeat it.

The general preview uses the full confirmed inventory. Application CVs use only
requested confirmed skills and up to three strongest matching projects; the source
profile is never pruned. The approved page frame stays unchanged. Application PDFs
over three pages are blocked for length review, with previous files retained.

Name

*Professional title*

011-666-3456  |  email  |  City  |  link

**PROFESSIONAL   OVERVIEW**

A paragraph. The headline is the first sentence. Then the real roles, companies, and stacks. Then the project names. The work-right line is last.

**WORK   EXPERIENCE**

Title | Company, Location    dates

* A bullet that already exists, closest to this job first

**PROJECTS**

Name | stack

* A bullet that already exists

**EDUCATION**

Degree | School, Location    dates

**SKILLS**

skill    skill    skill

Three columns. Each skill stays in its own cell, so a long name cannot run into the next one.

**LANGUAGES**

Spoken languages, as written on the general resume

## Companion cover letter

`src/render_cv.py` also renders `cover_letter.json` as a separate letter using
this template's page frame. The letter has the confirmed name/contact, job-specific
subject, salutation, paragraphs selected from confirmed claims, work-right wording,
and signature. It uses 11pt body text and normal paragraph flow. This companion
document does not change the resume layout or omit resume content.
