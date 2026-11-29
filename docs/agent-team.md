# Provider-neutral application agent team

Team mode uses actual independent host agents for judgment and writing, with Python for
state, constraints and rendering. Sami is the coordinator. Theo assesses the job;
Maya writes; Marco independently reviews. The Python search scouts still use
threads and public APIs. Their printed names are not evidence of AI execution.

## Run the team

Complete and confirm onboarding first. The morning CLI defaults to team review:

```powershell
python src/morning.py --skip-inbox
```

It discovers and assesses configured jobs, prepares private job artifacts and
stops before final team rendering. Sami then follows the repository's
[agent-team skill](../skills/agent-team/SKILL.md) using real host tools. Codex,
Claude, Cursor, DeepSeek or another assistant may coordinate the same files and
protocol. Tools differ by host/client; support for independent contexts must be
checked in the current session. Point the host to AGENTS.md and this skill if it
does not load repository instructions automatically. A Python command alone
cannot launch these external agents.

For each job, `src/team.py` provides preparation, result recording and
finalization. Use its `--help` for the supported arguments and result contract.
The operations are:

1. **Prepare:** export the current confirmed facts/preferences, full ad, selected
   CV content and job-specific writing brief into a private packet.
2. **Record Theo:** retain the actual assessment returned by the assessment agent,
   including priorities, supporting evidence, gaps and unanswered questions.
3. **Record Maya:** retain her proposed CV overview and cover-letter paragraphs,
   with the original fixed fields intact.
4. **Record Marco:** retain a different agent's source-based review of that exact
   draft. Approval covers the current profile, ad and document contents.
5. **Revise once if needed:** Maya addresses Marco's first findings; Marco
   rechecks the changed draft. Unresolved findings remain blocked.
6. **Finalize:** validate the final binding and hard constraints, then render the
   reviewed documents through the approved renderer. Inspect every page afterward.

The coordinator records real agent/session identifiers obtained from the host tools
and the actual provider/host name. Reuse each role's original identity on revision.
These are operator-recorded provenance, not cryptographic proof that a model ran.
The coordinator must observe the run and retain the actual returned result. A
fabricated identifier or self-authored review does not create an independent AI
review. Maya and Marco must have different identities and separate contexts.

## Commands and result contracts

Keep command options before the subcommand as shown. Use the same confirmed
profile root and job folder throughout; job folders must be under that root's
`outbox`. Use actual host-returned IDs, not the illustrative placeholders below.

```powershell
python src/team.py --root ROOT --folder JOB_FOLDER prepare
python src/team.py --root ROOT --folder JOB_FOLDER record --stage theo --agent-id OBSERVED_THEO_ID --provider HOST_NAME --input THEO_RESULT.json
python src/team.py --root ROOT --folder JOB_FOLDER record --stage maya --agent-id OBSERVED_MAYA_ID --provider HOST_NAME --input MAYA_RESULT.json
python src/team.py --root ROOT --folder JOB_FOLDER record --stage marco --agent-id OBSERVED_MARCO_ID --provider HOST_NAME --input MARCO_RESULT.json
python src/team.py --root ROOT --folder JOB_FOLDER finalize
```

Preparation exports `packet.json`, `cv_selection.json`, `writing_brief.json`,
baseline CV/letter JSON and `team.json`. It is idempotent for unchanged inputs,
not a way to reset the revision limit. Changed inputs require a new run/packet.
Record validates returned JSON and stage order. The host is responsible for actual
execution; recording a JSON file is never itself an AI invocation.

Each result echoes `input_digest` from the original packet:

- **Theo:** `decision` (recommended/stretch/needs_verification/excluded),
  `priorities` (strings), `evidence` (objects with exact original-ad `quote`
  strings), `concerns` (strings). Follow `prompts/theo.md` and `prompts/rank.md`.
- **Maya:** `cv_summary` (string), `letter_paragraphs` (nonempty strings),
  `claim_sources` (original `section`, zero-based `entry`/`bullet`, exact `claim`).
  Follow `prompts/maya.md` and `prompts/writer.md`. On the one revision, also echo
  `review_digest` from `team.json.last_review_digest` after reading Marco's report.
- **Marco:** `draft_digest` from the exact current `team.json`,
  `verdict` (approve/revise/block), `findings` (objects with severity/quote/action),
  `checks` with factual/editorial/job_specificity explicitly `checked` for approval.
  Approval requires no findings. Follow `prompts/marco.md` and `prompts/ats.md`.

Both the original input digest and current draft digest must be supplied to Marco
in his actual review context and echoed by him. The coordinator must not attach a
new draft digest to an old review. Replayed approvals for older drafts are rejected.
Full results and provider/agent IDs are retained in `team.json.events` and numbered
stage JSON files. Separate role identities are required; the same Maya and Marco
must be used for the revision/recheck, rather than swapping in favorable reviewers.

`finalize --no-render` exports reviewed text only and reports no application
readiness. Normal finalization stages the whole CV/letter package, runs the PDF
page limit, and replaces outputs only after both conversions succeed. Rendering,
extracted text, visual inspection and the person's application approval remain
separate. Even rendered results report `application_ready: false` until those
external steps have been completed; the tool does not submit applications.

Python checks fixed CV fields, selection, known CV skills/numbers and source
references. It cannot prove semantic entailment of free prose, human-like writing
or that a model actually ran. Marco must review every new sentence against the
originals. Provider/agent IDs are honest operator attestations, not authentication
or a cryptographic execution certificate.

## What the agents review

| Stage | Input | Completion evidence |
| --- | --- | --- |
| Theo | Original facts, preferences and complete ad | Source-backed assessment with gaps and eligibility uncertainty |
| Maya | Originals, Theo's assessment, selected CV and writing brief | Job-specific overview and letter draft, preserving fixed facts |
| Marco | Originals and the exact current draft | Independent findings or explicit approval of that draft |
| Python checks | Current inputs, recorded results and final draft | State/binding and hard-constraint validation |
| Rendering and inspection | Approved draft and approved template | Generated files, extracted-text checks and observed page inspection |

Maya's scope is deliberately narrow: the CV overview and letter paragraphs can
change; identity, work history, dates, source bullets, selected skills/projects,
education, spoken languages and fixed work-right fields remain protected. This
allows natural application prose without allowing a writing agent to manufacture
experience or expand the skill inventory.

Marco checks every new claim against the original evidence. He also checks whether
the application addresses the actual responsibilities, reads naturally and avoids
repetitive boilerplate. His review is not an employer ATS score, a guarantee of
selection, legal eligibility advice, or application approval. Mechanical checks
cannot establish those outcomes either.

## Failure and freshness

Missing stages remain pending. A rejected draft remains blocked. Changing the
confirmed profile, job ad or reviewed text invalidates the old review; a previous
approval cannot cover a different revision. Rendering failure preserves previous
successful outputs and must not be reported as application readiness. PDF
generation, extraction and visual inspection have separate outcomes.

When agents return findings, record the first report, one Maya revision and the
Marco recheck. A second failed review ends this loop. Sami reports the remaining
issues so the person can decide how to proceed.

## Automated baseline

Use `--review-mode automated` explicitly for the deterministic baseline. The
fictional offline demos also use automated mode and launch no AI agents. Their
factual checks and render tests are useful regressions but cannot prove that
Theo, Maya or Marco performed an AI review. Keep that status explicit in reports.

The team protocol is local orchestration through the chosen assistant host, not a background model API
service. It adds no sender, auto-apply browser, LinkedIn client or publication
step. The person's approval is still required for a specific application card,
and development merge/publication still requires manual acceptance.
