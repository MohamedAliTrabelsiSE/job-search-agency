"""Fictional run handoffs expose uncertainty without changing decisions."""
import unittest
import sys
import json
import tempfile
import io
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


class VerificationTest(unittest.TestCase):
    def test_relocation_assistance_does_not_answer_sponsorship(self):
        from handoff import verification_tasks
        card = {'decision': 'needs_verification', 'eligibility': {
            'status': 'needs_verification', 'visa_sponsorship': 'unknown',
            'relocation_assistance': 'offered', 'work_locations': ['germany'],
            'reasons': ['Confirm work-visa sponsorship and the hiring location with the employer.'],
            'evidence': [{'field': 'relocation_assistance', 'quote': 'relocation support', 'meaning': 'offered'}],
        }}
        tasks = verification_tasks(card, {'current_country': 'Egypt', 'places': ['Germany'],
                                          'needs_visa_sponsorship': True})
        sponsorship = next(t for t in tasks if t['field'] == 'visa_sponsorship')
        self.assertIn('sponsor', sponsorship['question'])
        self.assertEqual(sponsorship['evidence'][0]['quote'], 'relocation support')
        self.assertEqual(card['eligibility']['visa_sponsorship'], 'unknown')

    def test_candidate_duration_and_remote_permission_are_separate_questions(self):
        from handoff import verification_tasks
        card = {'decision': 'needs_verification', 'experience_requirement_years': 3,
                'confirmed_experience_years': None, 'eligibility': {
                    'status': 'needs_verification', 'reasons': ['Remote does not establish permission to work from the current country.']}}
        tasks = verification_tasks(card, {'current_country': 'Tunisia'})
        self.assertIn('Tunisia', next(t['question'] for t in tasks if t['field'] == 'remote_countries'))
        self.assertEqual(next(t['review_with'] for t in tasks if t['field'] == 'experience'), 'candidate')
        self.assertNotIn('visa_sponsorship', [t['field'] for t in tasks])

    def test_unknown_requirements_keep_the_exact_context(self):
        from handoff import verification_tasks
        tasks = verification_tasks({'decision': 'needs_verification',
                                    'unresolved_requirements': ['Required: experience with Acme Platform.']}, {})
        self.assertEqual(tasks[0]['evidence'][0]['quote'], 'Required: experience with Acme Platform.')
        self.assertEqual(verification_tasks({'decision': 'excluded'}, {}), [])


class HandoffWorkflowTest(unittest.TestCase):
    def setup_root(self, folder):
        from profile import confirm
        root = Path(folder)
        data = root / 'data'
        data.mkdir()
        for name in ('cv_facts', 'preferences'):
            (data / (name + '.json')).write_bytes((ROOT / 'config' / (name + '.example.json')).read_bytes())
        confirm(root, 'Ada Okonkwo')
        return root

    def test_ranked_handoff_shows_questions_errors_full_ads_and_files(self):
        from morning import run_workflow
        fixture = json.loads((ROOT / 'tests/fixtures/scout-reports.json').read_text())
        with tempfile.TemporaryDirectory() as folder:
            root = self.setup_root(folder)
            with redirect_stdout(io.StringIO()):
                summary = run_workflow(root, fixture['reports'], render=False, read_mail=False)
            run = root / 'data/runs' / summary['run_id']
            text = (run / 'thread.md').read_text(encoding='utf-8')
            self.assertIn('2 healthy, 1 failed, 3 attempted', text)
            self.assertIn('example-offline', text)
            self.assertIn('Will the employer sponsor', text)
            self.assertIn('no application resume', text)
            self.assertIn('resume', text)
            self.assertIn('cv.json', text)
            self.assertIn('PDF: not checked', text)
            self.assertLess(text.index('Backend Engineer'), text.index('Go Backend Developer'))
            self.assertIn('Full ad', text)
            shortlist = json.loads((run / 'shortlist.json').read_text())
            uncertain = next(c for c in shortlist['cards'] if c['decision'] == 'needs_verification')
            self.assertTrue(uncertain['verification_tasks'])
            self.assertEqual(len(summary['folders']), 2)
            reviews = json.loads((run / 'reviews.json').read_text())
            self.assertNotIn(uncertain['url'], [r['card']['url'] for r in reviews])

    def test_failed_search_gets_handoff_and_preserves_previous_pointer(self):
        from morning import run_workflow
        with tempfile.TemporaryDirectory() as folder:
            root = self.setup_root(folder)
            pointer = root / 'data/latest-run.json'
            pointer.write_text('{"run_id":"previous"}', encoding='utf-8')
            reports = [{'scout': 'worldwide', 'sources': [
                {'platform': 'ashby', 'company': 'offline', 'status': 'failed', 'error': 'timeout'}]}]
            with redirect_stdout(io.StringIO()):
                summary = run_workflow(root, reports, render=False, read_mail=False)
            self.assertEqual(summary['status'], 'failed')
            text = (root / 'data/runs' / summary['run_id'] / 'thread.md').read_text(encoding='utf-8')
            self.assertIn('Search failed', text)
            self.assertIn('timeout', text)
            self.assertEqual(json.loads(pointer.read_text())['run_id'], 'previous')

    def test_handoff_renders_external_ad_as_text_and_keeps_failures_distinct(self):
        from handoff import build_handoff
        card = {'url': 'javascript:alert(1)', 'company': '[click](https://example.com)',
                'title': 'Backend', 'decision': 'recommended', 'description': '<script>alert(1)</script>\n# fake heading'}
        with tempfile.TemporaryDirectory() as folder:
            review = {'card': card, 'folder': folder, 'first': [{'quote': 'unsupported claim'}],
                      'remaining': [{'quote': 'still unsupported'}], 'checks': {'pdf': 'not_checked'}}
            text = build_handoff({'run_id': 'fixture', 'status': 'partial'}, [card], [], [review], [
                {'scout': 'worldwide', 'market_discovery': {'mode': 'seed_only'},
                 'greenhouse_descriptions_skipped': 2}])
            self.assertNotIn('<script>', text)
            self.assertNotIn('](<javascript:', text)
            self.assertIn('&lt;script&gt;', text)
            self.assertIn('> \\# fake heading', text)
            self.assertIn('Mechanical findings: blocked', text)
            self.assertIn('AI team review: not run', text)
            self.assertNotIn('Maya revised once; Marco rechecked', text)
            self.assertIn('PDF: not checked', text)
            self.assertIn('Seed-only discovery', text)
            self.assertIn('Descriptions skipped: 2', text)

    def test_conversion_failure_shows_failed_pdf_without_claiming_success(self):
        from morning import run_workflow
        from unittest.mock import patch
        fixture = json.loads((ROOT / 'tests/fixtures/scout-reports.json').read_text())
        with tempfile.TemporaryDirectory() as folder:
            root = self.setup_root(folder)
            with redirect_stdout(io.StringIO()), patch('morning.render_files', side_effect=RuntimeError('fictional converter failure')):
                summary = run_workflow(root, fixture['reports'], render=True, read_mail=False)
            text = (root / 'data/runs' / summary['run_id'] / 'thread.md').read_text(encoding='utf-8')
            self.assertEqual(summary['folders'], [])
            self.assertEqual(text.count('PDF: failed'), 2)
            self.assertIn('fictional converter failure', text)
            self.assertNotIn('visual review still required', text)


if __name__ == '__main__':
    unittest.main()
