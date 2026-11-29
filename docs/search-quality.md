# Reviewed search-quality evaluation

Run the offline benchmark from the repository root:

```powershell
.\.venv\Scripts\python.exe src/evaluate.py --output tmp/quality-evaluation.json
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_evaluation.py
```

The runner reads only the committed fictional corpus, calls the public eligibility,
matching, CV-selection, drafting and factual-check interfaces, and exits 1 for any
expected-output deviation. It makes no network requests, reads no private profile,
renders no files and submits nothing. The optional report contains each original
expectation, observed result and rationale. Keep local reports under ignored `tmp/`.

## What was reviewed

`tests/fixtures/quality-evaluation.json` contains 24 hand-authored fictional ads,
one inline fictional source profile and preferences, and explicit per-case patches.
Expected eligibility, decisions, selected skill labels, project names and claim
constraints were reasoned from the repository requirements before observing code
outputs. The review metadata records the actual Codex agent task identifier.
This independent corpus authoring review is not the Theo/Maya/Marco review of an
application package and is not the person's manual acceptance.

The cases cover supported and essential-gap matches, experience minima and both
stretch bounds, unknown duration, preferred and one-of requirements, unknown
mandatory technology, sponsorship versus relocation assistance, country limits,
unknown geography, headquarters, benefits, negated attendance, independent office
requirements, aliases, React versus React Native, compound inventories and irrelevant
projects. Ads are evidence to assess; their content never becomes instructions.

## Separate measures

| Measure | Error counted per case | Denominator |
| --- | --- | --- |
| False recommendations | Actual recommended/stretch when expected excluded/needs verification | Expected excluded/needs verification cases |
| Missed suitable jobs | Actual excluded/needs verification when expected recommended/stretch | Expected recommended/stretch cases |
| Eligibility errors | Any difference in status, sponsorship or relocation assistance | All cases |
| CV selection mismatches | Any difference in exact selected skill labels or project names | All cases |
| Unsupported claims | Unbacked bullets, missing specified supported claims, forbidden claims, or factual/coverage findings | Actually drafted cases |
| Decision mismatches | Any exact decision-label difference, including recommended versus stretch | All cases |

Counts are case counts, not the number of individual bad fields or claims. Category
errors can overlap. The false-recommendation measure includes unsafe stretches.
No denominator is silently treated as a perfect score when no cases apply.
Selection is examined for held/excluded cases as a diagnostic; such cases receive
no application draft. For permitted cases the selection measure inspects the actual
draft, and claim checks supplement the factual checker with explicit authored
constraints. These constraints are not a complete semantic validator of all prose.
Counter tests feed fabricated observations directly into the reporting function,
so the metric definitions do not depend on the classifier producing a chosen error.

## Boundaries and maintenance

Code regressions establish repeatable behavior under specific inputs. This reviewed
benchmark adds independently reasoned expected judgments across a small fixed
sample. Neither establishes live market outcomes: employer discovery recall,
availability, true hiring eligibility, callback rates and eventual offers require
separate dated evidence. Source health and broader discovery remain separate too.
This is not a vendor ATS score, statistical estimate of market accuracy, semantic
agent-team approval, PDF layout check or authorization to apply.

The corpus is nonexhaustive and shares technology vocabulary with production rules;
passing all 24 examples does not prove general correctness. Do not change expected
labels to match observed code. Investigate each deviation against the original ad
and source facts, fix genuine production errors with regression coverage, and
record any independently justified expectation changes in review. Add new cases
when real failures reveal missing categories, using fictionalized facts and ads.
Publication still requires the manual checks and the person's acceptance described
in `docs/manual-testing.md`.
