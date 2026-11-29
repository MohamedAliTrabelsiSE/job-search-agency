"""Offline reviewed examples; separate error counts, never an ATS/vendor score."""
import argparse
import copy
import json
from pathlib import Path

from ats_check import findings
from cv_selection import selection_for
from draft_cv import draft
from eligibility import assess
from matching import compare

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CORPUS = ROOT / 'tests/fixtures/quality-evaluation.json'
SUITABLE = {'recommended', 'stretch'}


def observe(case, corpus):
    """Exercise public interfaces without network, private profiles or rendering."""
    facts = copy.deepcopy(corpus['facts'])
    facts.update(copy.deepcopy(case.get('facts_patch', {})))
    preferences = copy.deepcopy(corpus['preferences'])
    preferences.update(copy.deepcopy(case.get('preferences_patch', {})))
    card = dict(company='Fictional Evaluation Studio', title='Software Engineer',
                location='Remote, Global', path='worldwide',
                url='https://example.com/evaluation/' + case['id'])
    card.update(case['ad'])
    eligibility = assess(card, preferences, card['path'])
    card['eligibility'] = eligibility
    assessment = compare(card, facts)
    selection = selection_for(facts, card)
    # Selection is evaluated even for held/excluded ads, but no application is
    # drafted until the public decision and eligibility both permit it.
    result = {'eligibility': {key: eligibility[key] for key in
               ('status', 'visa_sponsorship', 'relocation_assistance')},
              'decision': assessment['decision'], 'skills': sorted(selection['skills']),
              'projects': sorted(facts['projects'][i]['name'] for i in selection['project_indices']),
              'drafted': False, 'claim_errors': [], 'factual_findings': []}
    if assessment['decision'] in SUITABLE and eligibility['status'] == 'eligible':
        cv = draft(facts, preferences, card)
        result['drafted'] = True
        result['skills'] = sorted(bit.strip() for row in cv['tech']
                                  for bit in row[1].split(',') if bit.strip())
        result['projects'] = sorted(project['name'] for project in cv['projects'])
        result['factual_findings'] = findings(cv, facts, card, preferences)
        # Independent hand-authored claim expectations supplement the checker.
        bullets = [bullet for section in ('experience', 'projects')
                   for entry in cv[section] for bullet in entry.get('bullets', [])]
        allowed = [bullet for section in ('experience', 'projects')
                   for entry in facts[section] for bullet in entry.get('bullets', [])]
        result['claim_errors'] += ['unsupported bullet: ' + bullet for bullet in bullets if bullet not in allowed]
        claims = case.get('claims', {})
        result['claim_errors'] += ['missing supported claim: ' + claim for claim in claims.get('supported', []) if claim not in bullets]
        candidate_text = json.dumps(cv, ensure_ascii=False).casefold()
        result['claim_errors'] += ['forbidden claim: ' + claim for claim in claims.get('forbidden', []) if claim.casefold() in candidate_text]
    return result


def score_results(cases, observations):
    """Count deviations independently of matching and factual-check algorithms."""
    if len(cases) != len(observations):
        raise ValueError('Every expected case requires exactly one observation')
    metrics = {name: {'errors': 0, 'sample_size': 0} for name in (
        'false_recommendations', 'missed_suitable_jobs', 'eligibility_errors',
        'cv_selection_mismatches', 'unsupported_claims', 'decision_mismatches')}
    details = []
    for case, actual in zip(cases, observations):
        expected = case['expected']
        expected_suitable = expected['decision'] in SUITABLE
        actual_suitable = actual['decision'] in SUITABLE
        errors = []
        def count(metric, applicable, failed):
            if applicable:
                metrics[metric]['sample_size'] += 1
                if failed:
                    metrics[metric]['errors'] += 1
                    errors.append(metric)
        count('false_recommendations', not expected_suitable, actual_suitable)
        count('missed_suitable_jobs', expected_suitable, not actual_suitable)
        count('decision_mismatches', True, actual['decision'] != expected['decision'])
        count('eligibility_errors', True, actual['eligibility'] != expected['eligibility'])
        count('cv_selection_mismatches', True,
              sorted(actual['skills']) != sorted(expected['skills']) or
              sorted(actual['projects']) != sorted(expected['projects']))
        claim_failures = actual.get('claim_errors', [])
        factual = [issue for issue in actual.get('factual_findings', [])
                   if issue['severity'] in ('factual', 'never_add', 'coverage')]
        count('unsupported_claims', actual.get('drafted', False), bool(claim_failures or factual))
        details.append({'id': case['id'], 'deviations': errors, 'expected': expected,
                        'observed': actual, 'rationale': case['rationale']})
    return {'case_count': len(cases), 'metrics': metrics,
            'passed': not any(item['errors'] for item in metrics.values()),
            'limits': 'Fictional nonexhaustive offline examples; no live market outcomes, '
                      'semantic team review, PDF review, ATS vendor score or user acceptance.',
            'cases': details}


def evaluate(corpus):
    cases = corpus['cases']
    if not cases or len({case['id'] for case in cases}) != len(cases):
        raise ValueError('Evaluation requires nonempty cases with unique IDs')
    return score_results(cases, [observe(case, corpus) for case in cases])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, default=DEFAULT_CORPUS)
    parser.add_argument('--output', type=Path, help='Optional JSON report; use ignored tmp/ for local results')
    args = parser.parse_args(argv)
    report = evaluate(json.loads(args.corpus.read_text(encoding='utf-8')))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"Reviewed fictional evaluation: {report['case_count']} cases")
    for name, metric in report['metrics'].items():
        print(f"{name}: {metric['errors']}/{metric['sample_size']}")
    print(report['limits'])
    for case in report['cases']:
        if case['deviations']:
            print(case['id'] + ': ' + ', '.join(case['deviations']))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
