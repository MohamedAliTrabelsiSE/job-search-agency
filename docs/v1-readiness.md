# v1 development readiness

Observations below are from 29 November 2026. The user authorized pushing,
merging and publishing the completed updates. They are released for public
testing as v1.0.0-rc.1; the external trial and manual stable-release acceptance
remain pending. Implementation checks and external acceptance are separate.

| Area | Observed outcome | Limit |
| --- | --- | --- |
| Actual AI team | Two fictional jobs assessed by `/root/live_theo`, written by `/root/live_maya` and independently reviewed by `/root/live_marco`, all in Codex | Other hosts still need observed acceptance |
| Revision loop | Marco requested editorial changes; Maya revised once and Marco approved each exact final draft | Review cannot invent missing source evidence |
| Documents | Two CVs and two letters rendered; all four one page, all page images inspected, DOCX/PDF paragraphs matched | No employer ATS test or user writing acceptance |
| Quality benchmark | 24 fictional cases match expectations: false recommendations 0/11, missed suitable jobs 0/13, eligibility 0/24, selection 0/24, unsupported claims 0/13 drafted cases, decision mismatch 0/24 | Small offline corpus, not live market accuracy |
| Employer evidence | Recording/review, separate fields, ad binding, seven-day expiry, contradictions and revocation covered by focused and workflow regressions | Records attest operator review; no employer authentication |
| Storage | Actual v0.3.1 tag archive demo upgraded and recovered; 21 original files retained byte-for-byte, recovered SQLite history matched, repeat upgrade no-op; Windows long-path backup regression fixed | Inspect restored absolute historical pointers and start a fresh search |
| Clean installation | Separate Windows Python 3.11 environment installed requirements; setup diagnostics, both offline demos and the evaluation passed from a clean public-source copy | Internal rehearsal; no external-user or Linux acceptance |
| README visuals | Six GIFs decode, five static/reduced-motion companions remain, office stays first, all 18 tracked visual assets retain original bytes | Asset checks do not establish browser rendering everywhere |

The actual team used private fictional data under ignored `tmp/team-demo/`.
Evidence includes `tmp/v1-team-acceptance.json`, exact packet/review records,
generated documents and preview images. Do not commit those files or reuse their
agent identifiers as evidence of another run. Bundled previews produced every
PNG/PDF, then reported Windows temporary-profile cleanup WinError 145; document
generation and visual inspection succeeded.

## Final engineering checks

The final local Windows regression run passed **191 tests**. The benchmark
passed all 24 cases, setup diagnostics reported dependencies and LibreOffice
available, and `git diff --check` passed. Diagnostics used an empty disposable
profile root and correctly reported onboarding incomplete. No real search or
mail access was performed by those checks.

Run against the final checkout and record actual outcomes:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests
.\.venv\Scripts\python.exe -X utf8 src/evaluate.py --output tmp/v1-search-quality.json
.\.venv\Scripts\python.exe -X utf8 src/doctor.py --root tmp/v1-check --json
git diff --check
```

Private rehearsal records are `tmp/v1-clean-install-acceptance.json` and
`tmp/v1-upgrade-acceptance.json`. These agent-operated checks do not count as
external users. CI must run on the eventual publication commit; local Windows
checks do not establish a current Linux CI result.

## Remaining stable-release acceptance

1. Conduct the planned 3–5 external-user trial. Record first-run friction,
   supported environments and defects privately; resolve blocking findings.
2. Have the person inspect the writing, application PDFs and README using
   [manual testing](manual-testing.md). Record actual acceptance in ignored
   `tmp/user-acceptance.md`; no acceptance is prefilled.
3. Review the final diff/archive for private files, run CI for the chosen commit,
   then obtain the person's merge/publication decision.

The implementation is available for review. Stable v1 acceptance remains pending
until these observations exist. Development checks create no merge, tag or release.
