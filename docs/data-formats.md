# Private storage formats, upgrades and recovery

Storage version 1 names the current local JSON/SQLite layout. It does not change
the confirmed profile or convert old application history into new outcomes.
Unversioned v0.3.1-compatible state remains readable. The explicit upgrade command
creates a verified private backup, then writes `data/storage-version.json`.
Existing workflow commands do not automatically run this upgrade.

## Persisted records

| Location | Contract |
| --- | --- |
| `data/storage-version.json` | Object with integer `schema_version: 1`, `upgraded_at` UTC timestamp and the relative `backup` path used by the upgrade. Absent means the legacy unversioned layout. |
| `data/cv_facts.json` | Confirmed source facts: contact/name/location/headline, every experience role and bullet, projects and bullets, education, skills (`tech`), languages, activities and `never_add`. Optional confirmed fields remain intact. See `config/cv_facts.example.json` and `src/profile.py` for validation. |
| `data/preferences.json` | Interest (`remote`, `relocate`, `both`), current country, destinations, work-right statements, sponsorship needs and optional matching/template policies. See `config/preferences.example.json`. |
| `data/profile-confirmation.json` | Name, confirmation timestamp and SHA-256 `digest` of the exact canonical `[facts, preferences]` JSON produced by `profile.digest`. Existence alone is not confirmation. Changed facts/preferences require the person's renewed review and confirmation. |
| `data/roles.json` | Legacy company-level exclusions, retained conservatively as originally stored. No migration drops exclusions or invents job-level outcomes. |
| `data/agency.sqlite3` | Operational history: `runs(id, started, status, details)`, `applications(job, company, status, updated, details)`, `sources(source, checked, status, details)` and append-only `application_events(job, status, updated, details)`. `details` contains JSON. Job keys use the normalized original job URL, retaining identity query parameters. |
| `data/latest-run.json` | The last processed run's `run_id`, folder and status. A failed search must not replace a previous successful pointer. |
| `data/runs/<run-id>/` | This run's scout reports, source health, shortlist, summary, reviews and `thread.md`; job packets/drafts/review records may be nested here. Never mix reports from different runs. |
| `data/employer-discovery.json` | Public-search leads and verified board discovery evidence; separate from board health and market coverage. |
| `data/employer-evidence.json` | Versioned employer evidence, bound to the job/ad with source quotes, observation/review timestamps and review state. It does not change candidate facts or silently override the original ad. |
| `outbox/` | Private general preview and application artifacts, including PDF/DOCX/text, original card, drafts, selection reasons and factual/rendering records as applicable. Existing artifacts do not themselves establish current review or submission approval. |

The SQLite application states are `prepared`, `approved`, `submitted`,
`duplicate_blocked` and `failed`. Observed employer evidence is required for the
submitted/duplicate outcomes; recording local state does not submit anything.
Snapshot/recovery preserves both job-level history and legacy exclusions.

Team `packet.json` and `team.json` have their own `schema_version: 1` and
profile/ad/draft digests. Actual observed provider/agent identities, stage events,
Marco findings, one Maya revision and Marco's recheck remain part of that record.
These are operator attestations; storage upgrade does not complete pending reviews,
renew stale approvals, certify PDFs or authorize applications. A record's own
schema version is separate from the storage-layout marker.

## Check and upgrade a v0.3.1 installation

Stop other searches, profile edits and application-history writers first. Keep a
separate copy of valuable private backups. Use the installed Python environment;
these examples use the repository's Windows virtual environment.

```powershell
.\.venv\Scripts\python.exe -X utf8 src/upgrade.py --root . check
.\.venv\Scripts\python.exe -X utf8 src/upgrade.py --root . upgrade
```

`check` reports `legacy` or `current`, file count and `upgrade_required`. It does
not create missing roots, rewrite profiles, confirm onboarding or print candidate
facts. It validates readable JSON and SQLite integrity, not the semantic validity
of every stored artifact. Use `profile.py show` and the normal confirmation rules
for onboarding. SQLite opens existing databases read-only; WAL-mode SQLite can
manage its own shared-memory companions during access.

`upgrade` copies private data into `data/backups/<timestamp-id>/payload/`, writes
the completion manifest and verifies it before writing the version marker. It
preserves source facts, preferences, confirmation, run pointers, legacy history,
review records and artifacts byte-for-byte. The source SQLite database is not
rewritten; the snapshot uses SQLite's backup API to preserve committed logical
contents, including WAL data, in a standalone database. Its physical database bytes
can differ. No new fields are inserted into facts/preferences, so their confirmation
digest stays valid. Previously unconfirmed or changed profiles stay unconfirmed.

A repeated upgrade of version 1 is a no-op: it creates no extra backup and leaves
the marker untouched. Unknown/future or malformed layout markers cause these
storage commands to exit 2 without upgrading. Profile reading also checks the
marker through `require_supported_version` before loading facts/preferences, so
confirmation and profile-based workflows fail closed on future versions. This
lightweight guard reads only the marker; it does not scan the outbox. Use a
compatible application for newer formats. Format checks do not replace each
business workflow's factual, eligibility and review validation.

Windows storage operations use extended paths, including SQLite filenames, so
nested backup payloads can exceed the legacy 260-character path limit.

## Take a snapshot and recover into a separate root

```powershell
.\.venv\Scripts\python.exe -X utf8 src/upgrade.py --root . snapshot
.\.venv\Scripts\python.exe -X utf8 src/upgrade.py recover --backup "data/backups/BACKUP-ID" --destination "tmp/recovered-copy"
```

The destination must be new or empty, separate from the backup tree. Recovery
verifies the complete manifest before creating it, copies files with exclusive
creation and checks copied hashes. It never overwrites an active profile, database
or artifacts. A legacy snapshot restores legacy storage; upgrading that recovered
copy is a separate explicit step. A current snapshot restores its current marker.

Inspect the recovered facts/preferences, confirmation state, application history,
run documents and PDFs privately before continuing. Absolute folder references
inside old run pointers/reviews remain unchanged to preserve evidence bytes; they
can still point to the original installation. Recovery is an export for inspection,
not automatic relocation/rebasing of an in-progress run. Start a fresh run using
the recovered root after inspecting it. Do not finalize an old run whose references
still point elsewhere. The restored marker's backup path is historical metadata;
backups themselves are excluded from snapshots and may not exist in the new root.

Each `manifest.json` has `schema_version: 1`, `source_version` (0 or 1), UTC
`created_at`, and `files` entries containing the root-relative POSIX `path`,
byte `size` and SHA-256 `sha256`. `manifest.json` is the completion marker; a
missing manifest, payload, entry, unexpected file, mismatched version or digest
blocks recovery. Absolute/traversing/duplicate paths, symbolic links, Windows
junctions and unsupported special files are rejected. Hashes detect corruption;
they do not authenticate an untrusted backup whose manifest was also modified.

Snapshots include arbitrary regular files under `data/` and `outbox/`, including
archives and employer evidence. They exclude `data/backups/` recursively and the
`agency.sqlite3` WAL/shared-memory/journal companions, whose committed contents are
covered by the database backup. Files outside those two trees, such as `.env`, mailbox credentials,
source resumes elsewhere, repository code, configuration and installed converters,
are not included. Files misplaced inside the private trees are included: handle
the entire backup as sensitive candidate data. Backups are local and unencrypted;
keep them out of commits and public reports. Empty directories are not preserved.

Backup compares ordinary source files before and after copying to detect changes.
The entire JSON/SQLite collection is not a transaction: pause writers to obtain a
consistent cross-file snapshot. On failure, source state remains available and an
incomplete backup can remain for diagnosis. A disk/copy failure during recovery
can leave a partial destination; inspect it and retry into another empty root.
No command deletes old backups or rolls active state backward automatically.

## Fictional acceptance check

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p test_upgrade.py -v
```

The tests create disposable profiles/history rather than reading real candidate
data. They exercise legacy confirmation preservation, renewed confirmation after
profile edits, both histories, latest-run/team/artifact bytes, WAL contents,
idempotence, new-root recovery and rejection of corruption, unsafe paths, failed
copies, unsupported versions and long Windows backup paths. Manual recovery inspection and the development
branch's acceptance gates still apply before merging or publishing.
