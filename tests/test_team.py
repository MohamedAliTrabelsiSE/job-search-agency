"""Host-neutral review records must not masquerade as actual model execution."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'tests')]
from test_tailoring import examples, PREFS
from profile import confirm
from state import write_json


class TeamTest(unittest.TestCase):
    def record(self, root, folder, stage, agent_id, result, provider='test-fixture'):
        from team import record_stage
        result = copy.deepcopy(result)
        state = json.loads((folder/'team.json').read_text())
        result['input_digest'] = state['input_digest']
        if stage == 'marco':
            result.setdefault('draft_digest', state['draft_digest'])
        if stage == 'maya' and state.get('last_review_digest'):
            result.setdefault('review_digest', state['last_review_digest'])
        return record_stage(root, folder, stage, agent_id, result, provider)

    def setup_job(self, root):
        facts, card, _ = examples()
        (root/'data').mkdir()
        write_json(root/'data/cv_facts.json', facts)
        write_json(root/'data/preferences.json', PREFS)
        confirm(root, facts['name'])
        folder = root/'outbox/job'
        write_json(folder/'card.json', card)
        return facts, card, folder

    def theo(self, card):
        return {'decision':'recommended', 'priorities':['API development'],
                'evidence':[{'quote':'Build order processing REST APIs and reliable webhook integrations.'}], 'concerns':[]}

    def maya(self, facts):
        return {'cv_summary':'Software Engineer with experience building REST APIs in TypeScript at Example Studio. '+PREFS['work_right']['remote'],
                'letter_paragraphs':['I built REST APIs in TypeScript with PostgreSQL transactions for order processing.'],
                'claim_sources':[{'section':'experience','entry':0,'bullet':0,'claim':facts['experience'][0]['bullets'][0]}]}

    def marco(self, verdict='approve'):
        return {'verdict':verdict, 'findings':[] if verdict == 'approve' else [{'severity':'editorial','quote':'opening','action':'make it job specific'}],
                'checks':{'factual':'checked','editorial':'checked','job_specificity':'checked'}}

    def test_prepare_exports_sources_but_cannot_claim_ai_review_or_finalize(self):
        from team import prepare, finalize
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); facts, card, folder = self.setup_job(root)
            packet = prepare(root, folder)
            self.assertEqual(packet['facts'], facts)
            self.assertEqual(packet['card'], card)
            self.assertEqual(json.loads((folder/'team.json').read_text())['events'], [])
            with self.assertRaises(ValueError):
                finalize(root, folder, render=False)

    def test_independent_review_unlocks_only_the_exact_reviewed_draft(self):
        from team import prepare, record_stage, finalize
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); facts, card, folder = self.setup_job(root)
            prepare(root, folder)
            with self.assertRaises(ValueError):
                self.record(root, folder, 'maya', 'writer-1', self.maya(facts))
            self.record(root, folder, 'theo', 'assessor-1', self.theo(card), provider='Claude')
            self.record(root, folder, 'maya', 'writer-1', self.maya(facts), provider='Cursor')
            with self.assertRaises(ValueError):
                self.record(root, folder, 'marco', 'writer-1', self.marco())
            self.record(root, folder, 'marco', 'reviewer-1', self.marco(), provider='DeepSeek')
            result = finalize(root, folder, render=False)
            self.assertFalse(result['application_ready'])
            self.assertTrue((folder/'cover_letter.txt').exists())
            checks = json.loads((folder/'ats.json').read_text())
            self.assertEqual(checks['ai_review']['status'], 'approved')
            self.assertNotEqual(checks['ai_review']['writer'], checks['ai_review']['reviewer'])
            cv = json.loads((folder/'cv.json').read_text()); cv['summary'] += ' Changed after review.'
            write_json(folder/'cv.json', cv)
            with self.assertRaises(ValueError):
                finalize(root, folder, render=False)

    def test_one_revision_and_recheck_then_no_second_rewrite(self):
        from team import prepare, record_stage, finalize
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); facts, card, folder = self.setup_job(root)
            prepare(root, folder)
            self.record(root, folder, 'theo', 'assessor', self.theo(card))
            self.record(root, folder, 'maya', 'writer', self.maya(facts))
            self.record(root, folder, 'marco', 'reviewer', self.marco('revise'))
            revision = self.maya(facts); revision['letter_paragraphs'].append('Thank you for considering my application.')
            self.record(root, folder, 'maya', 'writer', revision)
            self.record(root, folder, 'marco', 'reviewer', self.marco('revise'))
            with self.assertRaises(ValueError):
                self.record(root, folder, 'maya', 'writer', revision)
            with self.assertRaises(ValueError):
                finalize(root, folder, render=False)

    def test_stale_source_and_fake_claim_reference_are_rejected(self):
        from team import prepare, record_stage
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); facts, card, folder = self.setup_job(root)
            prepare(root, folder)
            self.record(root, folder, 'theo', 'assessor', self.theo(card))
            forged = self.maya(facts); forged['claim_sources'][0]['claim'] = 'Invented achievement'
            with self.assertRaises(ValueError):
                self.record(root, folder, 'maya', 'writer', forged)
            card['description'] += '\nA changed requirement.'; write_json(folder/'card.json', card)
            with self.assertRaises(ValueError):
                self.record(root, folder, 'maya', 'writer', self.maya(facts))

    def test_old_approval_cannot_be_replayed_after_revision(self):
        from team import prepare, finalize
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); facts, card, folder = self.setup_job(root)
            prepare(root, folder)
            self.record(root, folder, 'theo', 'assessor', self.theo(card))
            state = self.record(root, folder, 'maya', 'writer', self.maya(facts))
            old_hash = state['draft_digest']
            self.record(root, folder, 'marco', 'reviewer', self.marco('revise'))
            result = self.maya(facts); result['letter_paragraphs'].append('Thank you for considering my application.')
            self.record(root, folder, 'maya', 'writer', result)
            approval = self.marco(); approval['draft_digest'] = old_hash
            with self.assertRaises(ValueError):
                self.record(root, folder, 'marco', 'reviewer', approval)
            self.record(root, folder, 'marco', 'reviewer', self.marco())
            self.assertEqual(finalize(root, folder, render=False)['ai_review']['revision_count'], 1)

    def test_unknown_eligibility_and_theo_hold_never_finalize(self):
        from team import prepare, finalize
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); facts, card, folder = self.setup_job(root)
            original = copy.deepcopy(card)
            card['eligibility']['status'] = 'needs_verification'
            write_json(folder/'card.json', card)
            with self.assertRaises(ValueError):
                prepare(root, folder)
            write_json(folder/'card.json', original)
            prepare(root, folder)
            held = self.theo(original); held['decision'] = 'needs_verification'; held['concerns'] = ['Confirm a requirement.']
            self.record(root, folder, 'theo', 'assessor', held)
            with self.assertRaises(ValueError):
                finalize(root, folder, render=False)

    def test_letter_conversion_failure_preserves_whole_previous_package(self):
        from team import prepare, finalize
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); facts, card, folder = self.setup_job(root)
            prepare(root, folder)
            self.record(root, folder, 'theo', 'assessor', self.theo(card))
            self.record(root, folder, 'maya', 'writer', self.maya(facts))
            self.record(root, folder, 'marco', 'reviewer', self.marco())
            names = [f'{stem}.{suffix}' for stem in ('resume','cover_letter') for suffix in ('pdf','docx','txt')]
            for name in names:
                (folder/name).write_bytes(b'previous package')
            def fake_cv(cv, stage, preferences):
                for suffix in ('pdf','docx','txt'):
                    (stage/('resume.'+suffix)).write_bytes(b'new staged file')
            with patch('team.render_files', side_effect=fake_cv), patch('team.render_cover_letter_files', side_effect=RuntimeError('fixture letter conversion failed')):
                with self.assertRaises(RuntimeError):
                    finalize(root, folder)
            for name in names:
                self.assertEqual((folder/name).read_bytes(), b'previous package')
            self.assertFalse(json.loads((folder/'ats.json').read_text())['application_ready'])

    def test_team_mode_exports_pending_packets_without_calling_renderers(self):
        from morning import run_workflow
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import io
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); _, _, _ = self.setup_job(root)
            reports = json.loads((ROOT/'tests/fixtures/scout-reports.json').read_text())['reports']
            with patch('morning.render_files') as renderer, redirect_stdout(io.StringIO()):
                summary = run_workflow(root, reports, render=True, read_mail=False, review_mode='team')
            self.assertEqual(summary['status'], 'awaiting_team')
            self.assertEqual(summary['pending_team_reviews'], 2)
            self.assertEqual(summary['folders'], [])
            renderer.assert_not_called()
            for path in summary['team_packets']:
                folder = Path(path).parent
                self.assertEqual(json.loads((folder/'team.json').read_text())['events'], [])
                self.assertEqual(json.loads((folder/'ats.json').read_text())['ai_review']['status'], 'not_run')

    def test_recorded_progress_refreshes_only_the_matching_run(self):
        from morning import run_workflow
        from team import finalize
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import io
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); facts, _, _ = self.setup_job(root)
            reports = json.loads((ROOT/'tests/fixtures/personalization.json').read_text())['reports']
            with redirect_stdout(io.StringIO()):
                summary = run_workflow(root, reports, render=False, read_mail=False, review_mode='team')
            packet = Path(summary['team_packets'][0]); folder = packet.parent
            card = json.loads((folder/'card.json').read_text())
            self.record(root, folder, 'theo', 'assessor', self.theo(card))
            self.record(root, folder, 'maya', 'writer', self.maya(facts))
            self.record(root, folder, 'marco', 'reviewer', self.marco())
            # A newer unrelated run pointer must survive older run finalization.
            write_json(root/'data/latest-run.json', {'run_id':'newer','status':'complete'})
            finalize(root, folder, render=False)
            run = root/'data/runs'/summary['run_id']
            updated = json.loads((run/'summary.json').read_text())
            self.assertEqual(updated['pending_team_reviews'], 1)
            self.assertEqual(updated['status'], 'awaiting_team')
            self.assertEqual(json.loads((root/'data/latest-run.json').read_text())['run_id'], 'newer')
            self.assertIn('independent approval recorded', (run/'thread.md').read_text(encoding='utf-8'))

    def test_profile_change_invalidates_an_approved_review_even_after_reconfirmation(self):
        from team import prepare, finalize
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); facts, card, folder = self.setup_job(root)
            prepare(root, folder)
            self.record(root, folder, 'theo', 'assessor', self.theo(card))
            self.record(root, folder, 'maya', 'writer', self.maya(facts))
            self.record(root, folder, 'marco', 'reviewer', self.marco())
            facts['headline_default'] = 'Backend Engineer'
            write_json(root/'data/cv_facts.json', facts); confirm(root, facts['name'])
            with self.assertRaises(ValueError):
                finalize(root, folder, render=False)
