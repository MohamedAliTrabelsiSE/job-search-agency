"""Readable, run-local evidence handoffs. Questions never override assessments."""
from pathlib import Path
from urllib.parse import urlsplit
import re


def verification_tasks(card, preferences):
    if card.get('decision') != 'needs_verification':
        return []
    tasks = []
    eligibility = card.get('eligibility') or {}
    evidence = eligibility.get('evidence') or []
    reasons = eligibility.get('reasons') or []

    def add(field, question, quotes, owner='employer'):
        tasks.append({'field': field, 'question': question, 'evidence': quotes,
                      'review_with': owner, 'status': 'unanswered'})

    if eligibility.get('status') == 'needs_verification':
        remote = any('remote' in reason.lower() or 'geography' in reason.lower() for reason in reasons)
        if remote:
            country = preferences.get('current_country') or 'the confirmed current country'
            add('remote_countries', f'Can this role be performed fully remotely while working from {country}? Confirm permitted countries and any office attendance.',
                [e for e in evidence if e.get('field') in ('remote_countries', 'work_arrangement')])
        else:
            if (eligibility.get('visa_sponsorship') in ('unknown', 'conflicting', None)
                    and preferences.get('needs_visa_sponsorship', True)):
                add('visa_sponsorship', 'Will the employer sponsor the work visa needed for this role? Relocation assistance alone does not answer this.', evidence)
            if not eligibility.get('work_locations'):
                places = ', '.join(preferences.get('places') or []) or 'the selected relocation countries'
                add('work_locations', f'Which hiring location applies to this opening, and is relocation to {places} available?', evidence)
        if not tasks:
            add('eligibility', 'Confirm the permitted work country and work-right requirements for this opening with the employer.', evidence)
    for quote in card.get('unresolved_requirements') or []:
        add('requirements', 'What does this mandatory requirement mean, and which confirmed experience supports it?',
            [{'quote': quote}], 'candidate and employer')
    if card.get('experience_requirement_years') is not None and card.get('confirmed_experience_years') is None:
        add('experience', f"Review the source resume and confirm relevant experience duration against the ad's {card['experience_requirement_years']:g}-year requirement. Do not infer or add experience.",
            [e for e in card.get('requirement_evidence') or [] if e.get('kind') == 'required'], 'candidate')
    if any('Full job requirements could not be established' in reason for reason in card.get('decision_reasons') or []):
        add('full_requirements', 'Obtain and review the complete current requirements with the employer before assessing suitability.', card.get('requirement_evidence') or [])
    if not tasks:
        add('assessment', 'Review the decision reasons and full ad; resolve the unanswered requirements before requesting a resume.', card.get('requirement_evidence') or [], 'candidate and employer')
    return tasks


def _text(value):
    # External ad text is prose, never executable HTML or Markdown instructions.
    value = str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return re.sub(r'([\\`*_{}\[\]()#+!|])', r'\\\1', value)


def _link(label, url):
    try:
        valid = urlsplit(str(url)).scheme.lower() in ('https', 'http')
    except ValueError:
        valid = False
    if not valid or any(c in str(url) for c in '\r\n<>'):
        return _text(label) + ' (no public URL available)'
    safe = str(url).replace('(', '%28').replace(')', '%29').replace(' ', '%20')
    return f'[{_text(label)}](<{safe}>)'


def _error(value):
    if isinstance(value, dict):
        return ': '.join(str(value[key]) for key in ('company', 'job', 'error') if value.get(key)) or str(value)
    return str(value)


def build_handoff(summary, cards, skipped, reviews, reports):
    coverage = summary.get('coverage') or {}
    lines = ['# Search handoff', '', f"Run: {_text(summary['run_id'])} | Status: {_text(summary['status'])}", '',
             '## Coverage and failures', '',
             f"Configured boards: {coverage.get('healthy', 0)} healthy, {coverage.get('failed', 0)} failed, {coverage.get('attempted', 0)} attempted.", '',
             'Scope: configured company boards only; not the entire job market or all countries.',
             '', 'Run files: [shortlist and exclusions](shortlist.json), [source health](source-health.json), [summary](summary.json).', '']
    if summary['status'] == 'failed':
        lines.append('**Search failed. This is not evidence that no suitable jobs exist.**')
    elif coverage.get('limited'):
        lines.append('**Partial coverage: review the source and description errors below.**')
    lines.append('')
    for report in reports:
        discovery = report.get('market_discovery') or {'mode': 'fixture'}
        lines.append(f"- {_text(report.get('scout', 'unknown'))}: {len(report.get('candidates') or [])} candidates; discovery {_text(discovery.get('mode', 'unknown'))} (not exhaustive).")
        if discovery.get('mode') == 'seed_only':
            lines.append('  - Seed-only discovery: no current imported public-search evidence expanded this scout.')
        elif discovery.get('mode') == 'fixture':
            lines.append('  - Fixture reports; no live market search was performed by this run.')
        for source in report.get('sources') or []:
            if source.get('status') != 'healthy':
                lines.append(f"  - Failed board {_text(source.get('platform', ''))}/{_text(source.get('company', ''))}: {_text(source.get('error') or 'No error details supplied.')}")
        for error in report.get('errors') or []:
            lines.append('- Scout error: ' + _text(_error(error)))
        if report.get('greenhouse_descriptions_skipped'):
            lines.append('- Descriptions skipped: ' + _text(report['greenhouse_descriptions_skipped']))
    for error in summary.get('errors') or []:
        lines.append('- Run error: ' + _text(_error(error)))
    lines += ['', '## Jobs, best first', '',
              f'{len(cards)} shortlisted; {len(skipped)} excluded. Full excluded decisions remain in shortlist.json.',
              'Scores are deterministic overlap heuristics, not probabilities or employer ATS scores.']
    by_url = {review['card'].get('url'): review for review in reviews}
    for index, card in enumerate(cards, 1):
        eligibility = card.get('eligibility') or {}
        freshness = card.get('freshness') or {}
        lines += ['', f"### {index}. {_text(card.get('company', 'Company'))} / {_text(card.get('title', 'Role'))}", '',
                  _link('Original posting', card.get('url')), '',
                  f"- Decision: {_text(str(card.get('decision')).replace('_', ' '))} | Score: {_text(card.get('score', 0))}",
                  '- Matched skills: ' + _text(', '.join(card.get('matched_skills') or []) or 'None established'),
                  '- Missing required skills: ' + _text(', '.join(card.get('missing_required_skills') or []) or 'None extracted'),
                  '- Eligibility: ' + _text(eligibility.get('status', 'unknown').replace('_', ' ')),
                  '- Visa sponsorship: ' + _text(eligibility.get('visa_sponsorship', 'unknown')) +
                  ' | Relocation assistance: ' + _text(eligibility.get('relocation_assistance', 'unknown')),
                  '- Work locations extracted from location: ' + _text(', '.join(eligibility.get('work_locations') or []) or 'Unknown; review country evidence below'),
                  '- Freshness: ' + _text(freshness.get('status', 'unknown')) + '; observed listing is not a guarantee applications are open.']
        if card.get('experience_requirement_years') is not None:
            lines.append(f"- Experience: {_text(card.get('confirmed_experience_years'))} confirmed years / {_text(card['experience_requirement_years'])} required.")
        for reason in card.get('decision_reasons') or []:
            lines.append('- Decision reason: ' + _text(reason))
        for group in card.get('one_of_requirements') or []:
            lines.append('- One-of requirement: ' + _text(', '.join(group.get('options') or [])) +
                         ('; supported.' if group.get('satisfied') else '; no confirmed support.'))
        for evidence in (eligibility.get('evidence') or []) + (card.get('requirement_evidence') or []):
            lines.append('- Evidence (' + _text(evidence.get('field') or evidence.get('kind') or 'ad') + '): ' + _text(evidence.get('quote', '')))
        for evidence in eligibility.get('verification_evidence') or []:
            lines.append('- Reviewed employer evidence (' + _text(evidence['field']) + '): ' +
                         _text(evidence['quote']) + ' Source: ' + _text(evidence['source']))
        for note in eligibility.get('verification_notes') or []:
            lines.append('- Employer evidence note: ' + _text(note))
        if card.get('decision') == 'needs_verification':
            lines += ['', '**Needs verification — no application resume.**', '']
            for task in card.get('verification_tasks') or []:
                lines.append('- [ ] ' + _text(task['question']) + ' Review with: ' + _text(task['review_with']) + '.')
                for evidence in task.get('evidence') or []:
                    lines.append('  - Ad context: ' + _text(evidence.get('quote', '')))
        review = by_url.get(card.get('url'))
        if review:
            ai = review.get('ai_review') or {'status':'not_run'}
            theo = review.get('theo_assessment')
            if theo:
                lines += ['', '- Theo AI assessment: ' + _text(theo.get('decision', 'unknown').replace('_',' ')) + '.']
                for concern in theo.get('concerns') or []:
                    lines.append('  - Concern: ' + _text(concern))
            if ai.get('status') == 'approved':
                lines += ['', '- AI review: independent approval recorded.',
                          '- Writer: ' + _text(ai.get('writer')) + '; reviewer: ' + _text(ai.get('reviewer')) + '.',
                          '- Marco -> Maya: ' + ('findings returned once; Maya revised once; Marco rechecked.' if review['first'] else 'no findings; no revision.')]
            else:
                lines += ['', '- AI team review: ' + _text(ai.get('status', 'not_run').replace('_',' ')) +
                          '. Python checks are not an independent AI review.']
            lines.append('- Mechanical findings: ' + ('blocked.' if review['remaining'] else 'see checks below; not an ATS vendor score.'))
            for finding in review['first']:
                lines.append('  - First findings: ' + _text(finding.get('quote') or finding))
            for finding in review['remaining']:
                lines.append('  - Still blocked: ' + _text(finding.get('quote') or finding))
            folder = Path(review['folder'])
            lines.append(f"- Job folder: [open folder](<{folder.resolve().as_uri()}>)")
            check = review.get('checks') or {}
            lines.append('- PDF: ' + _text(check.get('pdf', 'not_checked').replace('_', ' ')) + '.')
            lines.append('- CV page limit: ' + _text(check.get('page_limit', 'not_checked').replace('_', ' ')) + '.')
            lines.append('- Cover letter facts: ' + _text(check.get('cover_letter_facts', 'not_checked').replace('_', ' ')) +
                         '; PDF: ' + _text(check.get('cover_letter_pdf', 'not_checked').replace('_', ' ')) + '.')
            lines.append('- Writing quality: editorial review required; factual checks do not certify natural or persuasive wording.')
            for limitation in (review.get('writing_review') or {}).get('limitations') or []:
                lines.append('  - Writing limitation: ' + _text(limitation))
            if folder.exists():
                for path in sorted(folder.iterdir()):
                    if path.is_file():
                        lines.append(f'- [{_text(path.name)}](<{path.resolve().as_uri()}>)')
        lines += ['', 'Full ad (source text; review requirements in context):', '']
        lines.extend('> ' + _text(line) for line in str(card.get('description') or card.get('excerpt') or 'Full ad unavailable.').splitlines())
    lines += ['', '## Review before applying', '',
              'Resolve eligibility and requirement questions with evidence, then reassess. Questions are not overrides or approval.',
              'Factual checking, PDF conversion, visual inspection and employer ATS behavior are separate checks.',
              'Nothing submitted or sent. Approve a specific application card only after reviewing its ad and documents.']
    return '\n'.join(lines) + '\n'
