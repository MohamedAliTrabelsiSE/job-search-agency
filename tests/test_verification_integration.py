"""Fictional workflow integration; recorded team events simulate no real agents."""
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from morning import run_workflow
from profile import confirm
from state import write_json
from team import current, finalize, prepare, record_stage
from verification import assess_with_records, load_records, record_evidence, review_evidence


class VerificationIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.facts = json.loads((ROOT / 'config/cv_facts.example.json').read_text(encoding='utf-8'))
        self.prefs = json.loads((ROOT / 'config/preferences.example.json').read_text(encoding='utf-8'))
        write_json(self.root / 'data/cv_facts.json', self.facts)
        write_json(self.root / 'data/preferences.json', self.prefs)
        confirm(self.root, self.facts['name'])
        fixture = json.loads((ROOT / 'tests/fixtures/scout-reports.json').read_text(encoding='utf-8'))
        self.report = copy.deepcopy(next(report for report in fixture['reports'] if report['scout'] == 'dach'))
        self.card = dict(self.report['candidates'][0], path='relocation')
        self.folder = self.root / 'outbox/verification-job'

    def records(self):
        return load_records(self.root / 'data/employer-evidence.json')

    def evidence(self, field='visa_sponsorship', quote='We sponsor work visas.', accept=True):
        record = record_evidence(self.root, self.card, field, quote, 'https://example.com/fictional-employer-response')
        if accept:
            review_evidence(self.root, record['id'], 'accepted', 'Fictional Operator', 'Read the original role-specific employer response.')
        return record

    def revoke(self, record):
        review_evidence(self.root, record['id'], 'rejected', 'Fictional Operator', 'Employer withdrew this eligibility assurance.')

    def run_fixture(self):
        with redirect_stdout(io.StringIO()), patch('morning.render_files') as renderer:
            summary = run_workflow(self.root, [copy.deepcopy(self.report)], render=False,
                                   read_mail=False, review_mode='team')
        renderer.assert_not_called()
        return summary

    def save_direct_card(self):
        card = copy.deepcopy(self.card)
        card['decision'] = 'recommended'
        card['eligibility'] = assess_with_records(card, self.prefs, card['path'], self.records())
        write_json(self.folder / 'card.json', card)
        return card

    def approve_fixture_packet(self, folder):
        packet = json.loads((folder / 'packet.json').read_text(encoding='utf-8'))
        def record(stage, result):
            state = json.loads((folder / 'team.json').read_text(encoding='utf-8'))
            result['input_digest'] = state['input_digest']
            if stage == 'marco':
                result['draft_digest'] = state['draft_digest']
            return record_stage(self.root, folder, stage, 'simulated-' + stage, result,
                                provider='unittest-fixture-no-model-execution')
        record('theo', {'decision': 'recommended', 'priorities': ['TypeScript'],
                        'evidence': [{'quote': 'Required: TypeScript.'}], 'concerns': []})
        record('maya', {'cv_summary': packet['baseline_cv']['summary'],
                        'letter_paragraphs': packet['baseline_letter']['paragraphs'],
                        'claim_sources': [{'section': 'experience', 'entry': 0, 'bullet': 0,
                                           'claim': self.facts['experience'][0]['bullets'][0]}]})
        record('marco', {'verdict': 'approve', 'findings': [],
                         'checks': {'factual': 'checked', 'editorial': 'checked', 'job_specificity': 'checked'}})

    def test_morning_consumes_accepted_sponsor_evidence_and_preserves_original_ad(self):
        record = self.evidence(accept=False)
        original = copy.deepcopy(self.report)
        held = self.run_fixture()
        self.assertEqual(held['pending_team_reviews'], 0)
        self.assertEqual(len(held['needs_verification']), 1)
        review_evidence(self.root, record['id'], 'accepted', 'Fictional Operator', 'Read exact employer source for the role.')
        accepted = self.run_fixture()
        self.assertEqual(accepted['status'], 'awaiting_team', accepted['errors'])
        self.assertEqual(accepted['pending_team_reviews'], 1)
        self.assertEqual(accepted['needs_verification'], [])
        folder = Path(accepted['team_packets'][0]).parent
        card = json.loads((folder / 'card.json').read_text(encoding='utf-8'))
        self.assertEqual(card['path'], 'relocation')
        self.assertEqual(card['decision'], 'recommended')
        self.assertEqual(card['eligibility']['status'], 'eligible')
        self.assertEqual(card['eligibility']['verification_evidence'][0]['id'], record['id'])
        self.assertEqual(card['description'], self.card['description'])
        self.assertEqual(self.report, original)
        self.assertFalse((folder / 'resume.pdf').exists())
        thread = (self.root / 'data/runs' / accepted['run_id'] / 'thread.md').read_text(encoding='utf-8')
        self.assertIn('We sponsor work visas.', thread)
        self.assertIn('https://example.com/fictional-employer-response', thread)

    def test_morning_relocation_assistance_evidence_still_waits_for_sponsorship(self):
        self.evidence(field='relocation_assistance', quote='Relocation assistance is offered.')
        summary = self.run_fixture()
        self.assertEqual(summary['pending_team_reviews'], 0)
        self.assertEqual(summary['needs_verification'][0]['eligibility']['visa_sponsorship'], 'unknown')
        self.assertEqual(summary['needs_verification'][0]['decision'], 'needs_verification')

    def test_prepare_honors_direct_relocation_path_without_scout(self):
        self.evidence()
        card = self.save_direct_card()
        self.assertNotIn('scout', card)
        packet = prepare(self.root, self.folder)
        self.assertEqual(packet['card']['eligibility']['status'], 'eligible')
        current(self.root, self.folder)

    def test_prepare_rejects_evidence_revoked_after_card_assessment(self):
        record = self.evidence()
        self.save_direct_card()
        self.revoke(record)
        with self.assertRaisesRegex(ValueError, 'evidence'):
            prepare(self.root, self.folder)
        self.assertFalse((self.folder / 'packet.json').exists())

    def test_current_and_finalize_reject_revocation_after_recorded_approval(self):
        record = self.evidence()
        summary = self.run_fixture()
        self.assertEqual(summary['pending_team_reviews'], 1, summary['errors'])
        folder = Path(summary['team_packets'][0]).parent
        self.approve_fixture_packet(folder)
        baseline = finalize(self.root, folder, render=False)
        self.assertFalse(baseline['application_ready'])
        existing = (folder / 'resume.txt').read_bytes()
        self.revoke(record)
        with self.assertRaisesRegex(ValueError, 'evidence'):
            current(self.root, folder)
        with patch('team.render_files') as renderer:
            with self.assertRaisesRegex(ValueError, 'evidence'):
                finalize(self.root, folder)
        renderer.assert_not_called()
        self.assertEqual((folder / 'resume.txt').read_bytes(), existing)
        # A new search sees the revocation too; the old successful package is
        # retained but cannot certify eligibility for a new application.
        after = self.run_fixture()
        self.assertEqual(after['pending_team_reviews'], 0)
        self.assertEqual(len(after['needs_verification']), 1)

    def test_new_reviewed_contradiction_blocks_packet_that_originally_used_only_ad(self):
        self.card['description'] += ' We sponsor work visas.'
        self.save_direct_card()
        packet = prepare(self.root, self.folder)
        self.assertEqual(packet['card']['eligibility']['verification_evidence'], [])
        self.evidence(quote='No visa sponsorship.')
        with self.assertRaises(ValueError):
            current(self.root, self.folder)


if __name__ == '__main__':
    unittest.main()
