# README visuals

The README uses the original dark/gold story style: documents move between
participants, the CV fills with source-backed content, and highlights direct
attention to the next step. The office animation is still the first item.

## Preserve the visual identity

Keep the office scene first and preserve the story assets, their dark/gold style,
section placement, direct static links and reduced-motion `<picture>` sources.
Documentation cleanup updates the surrounding text and may fold technical detail
into expandable sections; it must not remove the visual story or hide it inside
those sections. Keep earlier artwork files available too.

When behavior changes, explain it beside the existing illustration. If artwork
needs updating, preserve the original purpose and style, retain the companion
static view, and inspect the replacement before changing the README reference.
The illustrations show workflow concepts; the current prose explains team-mode
execution, selective application CVs and their three-page limit.

Before merge/publication, compare README media references with the accepted base,
check every local asset exists, and review binary changes/deletions under `docs/`
and changes to `tools/render_story_animations.py`. For a text-only update, existing
visual assets should be byte-identical. Open the README to check that all story
sections remain visible and technical `<details>` blocks expand correctly.

## Active assets

- `the-office.gif`: original office scene, unchanged.
- `how-it-works.gif`: six scenes following Sami, confirmed onboarding, selected
  scouts, evidence-based fit, drafting/checking, and the stop for user review.
- `who-searches.gif`: original remote/relocate/both selector, unchanged.
- `the-page.gif`: the approved CV fills, relevant claims rise, and long content
  continues onto another sheet. PDF and DOCX retain the same content.
- `ats-loop.gif`: Maya hands the draft to Marco; findings return once, Maya fixes
  once, and Marco rechecks. The filename is historical: this is a factual check,
  not an employer's ATS simulation.
- `job-decisions.gif`: an ad enters country, expertise and requirement assessment,
  then receives a supported decision or a verification hold/exclusion.

The four updated story diagrams loop over 8–12 seconds. Text stays still within
each scene while documents move; there are no text crossfades or flashing. Each
guide has a `*-static.png` companion showing every scene. The README supplies
reduced-motion sources and direct static links. No private candidate data appears.

## Regenerate

From the repository root, with an optional artwork dependency:

```powershell
python -m pip install Pillow
python tools/render_story_animations.py
```

Use `.venv\Scripts\python.exe` on Windows if needed. The renderer uses Segoe UI on
Windows, DejaVu Sans on Linux, or Arial on macOS. Font differences can affect text
spacing; inspect every scene after rendering. `--output PATH` writes a separate
review folder. The original scout GIF is read only to extract held scenes for its
static alternative; neither it nor the office GIF is regenerated.

Review the GIFs at normal README width. Check moving-document paths, readable
labels, no clipping, every frame decoding, correct decision gates and full loops.
In automated mode the names label Python stages. In team mode the host runs actual
independent Theo/Maya/Marco agents; the scripts persist their records. Keep these
meanings clear in surrounding prose rather than treating an animation as proof
that an AI review ran.

The earlier blue/teal slideshow assets and their two rendering scripts remain in
the repository as prior designs. The README no longer references them. The old
`what-passes.png` is also unused because its bare-remote eligibility explanation
does not match the current conservative checks.
