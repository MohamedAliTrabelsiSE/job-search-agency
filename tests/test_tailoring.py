"""Different job needs must select different supported arguments, not just names."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
BASE = json.loads((ROOT / 'config/cv_facts.example.json').read_text())
PREFS = json.loads((ROOT / 'config/preferences.example.json').read_text())


def examples():
    facts = copy.deepcopy(BASE)
    facts['headline_default'] = 'Software Engineer'
    facts['tech'] = [['Languages', 'TypeScript, Python'], ['Web', 'React, Node.js, REST APIs, PostgreSQL, Playwright']]
    facts['experience'][0]['title'] = 'Software Engineer'
    facts['experience'][0]['stack'] = 'TypeScript, React, Node.js, PostgreSQL'
    facts['experience'][0]['bullets'] = [
        'Built REST APIs in TypeScript with PostgreSQL transactions for order processing.',
        'Implemented React onboarding forms with keyboard navigation and clear validation errors.',
        'Added Playwright tests for account registration and form validation.',
        'Reduced duplicate webhook processing by adding idempotency checks and retry handling.',
    ]
    facts['projects'] = [
        {'name': 'Order Relay', 'stack': 'TypeScript, Node.js', 'bullets': [
            'Built a webhook integration with idempotency checks and retry handling.']},
        {'name': 'Signup Studio', 'stack': 'React, TypeScript', 'bullets': [
            'Built accessible React registration forms with keyboard navigation.']},
    ]
    common = {'path': 'worldwide', 'decision': 'recommended', 'eligibility': {'status': 'eligible'}}
    api = dict(common, company='Order Bridge', title='Backend Engineer', url='https://example.com/api',
               description='Responsibilities:\nBuild order processing REST APIs and reliable webhook integrations.\nHandle retries and prevent duplicate processing.\nRequired:\nTypeScript, Node.js and PostgreSQL.')
    web = dict(common, company='Welcome Studio', title='Frontend Engineer', url='https://example.com/web',
               description='Responsibilities:\nBuild accessible React onboarding forms with keyboard navigation.\nTest account registration and form validation.\nRequired:\nReact, TypeScript and Playwright.')
    return facts, api, web


class TailoringTest(unittest.TestCase):
    def test_same_profile_yields_distinct_letter_arguments_and_cv_overviews(self):
        from cover_letter import draft_letter, letter_text
        from draft_cv import draft
        facts, api, web = examples()
        api_letter = draft_letter(facts, PREFS, api)
        web_letter = draft_letter(facts, PREFS, web)
        self.assertIn('webhook', letter_text(api_letter).lower())
        self.assertIn('keyboard navigation', letter_text(web_letter).lower())
        self.assertNotIn('I built REST APIs', letter_text(web_letter))
        self.assertNotIn('can substantiate against', letter_text(web_letter))
        self.assertNotEqual([p['claim'] for p in api_letter['provenance']],
                            [p['claim'] for p in web_letter['provenance']])
        api_cv, web_cv = draft(facts, PREFS, api), draft(facts, PREFS, web)
        self.assertNotEqual(api_cv['summary'], web_cv['summary'])
        self.assertNotEqual(api_cv['experience'][0]['bullets'][0], web_cv['experience'][0]['bullets'][0])
        self.assertIn('PostgreSQL', api_cv['summary'])
        self.assertIn('React', web_cv['summary'])
        for cv in (api_cv, web_cv):
            self.assertCountEqual(cv['experience'][0]['bullets'], facts['experience'][0]['bullets'])
            expected_project = 'Order Relay' if cv is api_cv else 'Signup Studio'
            self.assertEqual([project['name'] for project in cv['projects']], [expected_project])
            from ats_check import findings
            self.assertEqual(findings(cv, facts, api if cv is api_cv else web, PREFS), [])

    def test_thin_source_is_reported_instead_of_padded_with_invented_experience(self):
        from cover_letter import draft_letter
        _, api, _ = examples()
        letter = draft_letter(BASE, PREFS, api)
        self.assertTrue(letter['tailoring']['limitations'])
        self.assertIn('editorial', letter['tailoring']['editorial_review'])
        self.assertNotIn('I reduced duplicate', ' '.join(letter['paragraphs']))

    def test_benefits_and_bonus_requirements_do_not_drive_the_argument(self):
        from tailoring import evidence_plan
        facts, api, _ = examples()
        card = dict(api, description=api['description'] + '\nBenefits:\nPlaywright testing courses and React onboarding workshops.\nPreferred:\nReact.')
        plan = evidence_plan(facts, card)
        self.assertNotIn('user onboarding', plan['job']['focus'])
        self.assertNotIn('automated testing', plan['job']['focus'])
        self.assertNotIn('React', plan['selected_claims'][0]['skills'])

    def test_negated_source_claim_is_not_recast_as_an_achievement(self):
        from cover_letter import draft_letter
        facts, api, _ = examples()
        facts['experience'][0]['bullets'] = ['Never built REST APIs or handled webhooks.']
        facts['projects'] = []
        letter = draft_letter(facts, PREFS, api)
        self.assertEqual(letter['provenance'], [])
        self.assertTrue(letter['tailoring']['limitations'])


if __name__ == '__main__':
    unittest.main()
