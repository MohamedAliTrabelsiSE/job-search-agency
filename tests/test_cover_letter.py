"""Application letters use confirmed claims, never job-ad claims as experience."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
FACTS = json.loads((ROOT / 'config/cv_facts.example.json').read_text())
PREFS = json.loads((ROOT / 'config/preferences.example.json').read_text())
CARD = {'company': 'Example Hiring', 'title': 'Backend Engineer', 'url': 'https://example.com/jobs/1',
        'description': 'Required: TypeScript and REST APIs. Kubernetes preferred.',
        'matched_skills': ['TypeScript', 'REST APIs'], 'decision': 'recommended', 'path': 'worldwide',
        'eligibility': {'status': 'eligible'}}


class CoverLetterTest(unittest.TestCase):
    def test_letter_is_job_specific_with_exact_source_claims_and_provenance(self):
        from cover_letter import draft_letter, letter_findings, letter_text
        letter = draft_letter(FACTS, PREFS, CARD)
        text = letter_text(letter)
        self.assertIn('Backend Engineer position at Example Hiring', text)
        from tailoring import first_person
        self.assertIn(first_person(FACTS['experience'][0]['bullets'][0]), text)
        self.assertIn(FACTS['experience'][0]['bullets'][0], [item['claim'] for item in letter['provenance']])
        self.assertIn(PREFS['work_right']['remote'], text)
        self.assertNotIn('Kubernetes', text)
        self.assertTrue(letter['provenance'])
        self.assertEqual(letter_findings(letter, FACTS, PREFS, CARD), [])

    def test_invented_claim_and_modified_provenance_are_blocked(self):
        from cover_letter import draft_letter, letter_findings
        letter = draft_letter(FACTS, PREFS, CARD)
        letter['paragraphs'].append('I have ten years of Kubernetes expertise.')
        self.assertTrue(letter_findings(letter, FACTS, PREFS, CARD))
        letter = draft_letter(FACTS, PREFS, CARD)
        letter['provenance'][0]['claim'] = 'Invented achievement'
        self.assertTrue(letter_findings(letter, FACTS, PREFS, CARD))

    def test_unknown_eligibility_never_gets_a_letter(self):
        from cover_letter import draft_letter
        for decision, status in [('needs_verification', 'needs_verification'), ('excluded', 'excluded'), ('recommended', 'unknown')]:
            card = dict(CARD, decision=decision, eligibility={'status': status})
            with self.assertRaises(ValueError):
                draft_letter(FACTS, PREFS, card)

    def test_conversion_failure_retains_previous_cover_letter_files(self):
        from cover_letter import draft_letter
        from render_cv import render_cover_letter_files
        from unittest.mock import patch
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            for suffix in ('pdf', 'docx', 'txt'):
                (target / ('cover_letter.' + suffix)).write_bytes(b'previous successful file')
            with patch('render_cv.to_pdf', side_effect=RuntimeError('fictional conversion failure')):
                with self.assertRaises(RuntimeError):
                    render_cover_letter_files(draft_letter(FACTS, PREFS, CARD), target)
            for suffix in ('pdf', 'docx', 'txt'):
                self.assertEqual((target / ('cover_letter.' + suffix)).read_bytes(), b'previous successful file')

    def test_workflow_pairs_each_resume_with_letter_and_holds_unknown_jobs(self):
        from morning import run_workflow
        from profile import confirm
        from contextlib import redirect_stdout
        import tempfile
        import io
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'data').mkdir()
            for name in ('cv_facts', 'preferences'):
                (root / 'data' / (name + '.json')).write_bytes((ROOT / 'config' / (name + '.example.json')).read_bytes())
            confirm(root, FACTS['name'])
            reports = json.loads((ROOT / 'tests/fixtures/scout-reports.json').read_text())['reports']
            with redirect_stdout(io.StringIO()):
                summary = run_workflow(root, reports, render=False, read_mail=False)
            self.assertEqual(len(summary['folders']), 2)
            for output in summary['folders']:
                target = Path(output)
                self.assertTrue((target / 'cv.json').is_file())
                self.assertTrue((target / 'cover_letter.txt').is_file())
                self.assertTrue((target / 'cover_letter.json').is_file())
                check = json.loads((target / 'ats.json').read_text())
                self.assertEqual(check['checks']['cover_letter_facts'], 'checked')
                self.assertEqual(check['checks']['cover_letter_pdf'], 'not_checked')
            letters = list((root / 'outbox').glob('**/cover_letter.json'))
            self.assertEqual(len(letters), 2)
            self.assertNotIn('example-move', [json.loads(p.read_text(encoding='utf-8'))['company'] for p in letters])

    def test_letter_conversion_failure_does_not_label_resume_as_failed(self):
        from morning import run_workflow
        from profile import confirm
        from contextlib import redirect_stdout
        from unittest.mock import patch
        import tempfile
        import io
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'data').mkdir()
            for name in ('cv_facts', 'preferences'):
                (root / 'data' / (name + '.json')).write_bytes((ROOT / 'config' / (name + '.example.json')).read_bytes())
            confirm(root, FACTS['name'])
            reports = json.loads((ROOT / 'tests/fixtures/scout-reports.json').read_text())['reports']
            with redirect_stdout(io.StringIO()), patch('morning.render_files'), patch('morning.render_cover_letter_files', side_effect=RuntimeError('fictional letter failure')):
                summary = run_workflow(root, reports, render=True, read_mail=False)
            self.assertEqual(summary['folders'], [])
            for path in (root / 'outbox').glob('**/ats.json'):
                check = json.loads(path.read_text())['checks']
                self.assertIn('rendered', check['pdf'])
                self.assertEqual(check['cover_letter_pdf'], 'failed')


if __name__ == '__main__':
    unittest.main()
