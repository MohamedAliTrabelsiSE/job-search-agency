"""Setup diagnostics must work before onboarding and never expose profile facts."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DoctorCliTest(unittest.TestCase):
    def run_doctor(self, folder, *args, isolated=False):
        return subprocess.run(
            [sys.executable, *(['-S'] if isolated else []), str(ROOT / 'src/doctor.py'),
             '--root', str(folder), '--json', *args], capture_output=True, text=True,
        )

    def test_empty_profile_can_check_setup_without_creating_private_state(self):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, str(ROOT / 'src/doctor.py'), '--root', folder, '--json'],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertTrue(report['setup_ready'])
            self.assertFalse(report['search_ready'])
            self.assertEqual(report['profile_status'], 'missing')
            self.assertIn('AGENTS.md', ' '.join(report['next_steps']))
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_missing_dependency_has_install_instructions_without_import_crash(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_doctor(folder, isolated=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            report = json.loads(result.stdout)
            self.assertFalse(report['setup_ready'])
            self.assertIn('pip install -r requirements.txt', result.stdout)

    def test_profile_required_mode_blocks_missing_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_doctor(folder, '--require-profile')
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(json.loads(result.stdout)['profile_status'], 'missing')

    def test_malformed_private_data_is_redacted_and_not_modified(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'data'
            data.mkdir()
            secret = 'PRIVATE_SENTINEL_CONTACT'
            (data / 'cv_facts.json').write_text(json.dumps({'name': secret}), encoding='utf-8')
            (data / 'preferences.json').write_text('{malformed', encoding='utf-8')
            before = {p.name: p.read_bytes() for p in data.iterdir()}
            result = self.run_doctor(folder, '--require-profile')
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(json.loads(result.stdout)['profile_status'], 'needs_review')
            self.assertNotIn(secret, result.stdout + result.stderr)
            self.assertEqual(before, {p.name: p.read_bytes() for p in data.iterdir()})

    def test_confirmation_is_bound_to_current_facts(self):
        sys.path.insert(0, str(ROOT / 'src'))
        from profile import confirm
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'data'
            data.mkdir()
            for name in ('cv_facts', 'preferences'):
                (data / (name + '.json')).write_bytes((ROOT / 'config' / (name + '.example.json')).read_bytes())
            confirm(Path(folder), 'Ada Okonkwo')
            result = self.run_doctor(folder, '--require-profile')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stdout)['search_ready'])
            facts_path = data / 'cv_facts.json'
            facts = json.loads(facts_path.read_text(encoding='utf-8'))
            facts['name'] = 'PRIVATE_CHANGED_NAME'
            facts_path.write_text(json.dumps(facts), encoding='utf-8')
            result = self.run_doctor(folder, '--require-profile')
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse(json.loads(result.stdout)['search_ready'])
            self.assertNotIn('PRIVATE_CHANGED_NAME', result.stdout + result.stderr)

    def test_require_pdf_agrees_with_detection(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_doctor(folder, '--require-pdf')
            report = json.loads(result.stdout)
            self.assertEqual(result.returncode, 0 if report['pdf_available'] else 2)
            self.assertIn('layout check', ' '.join(report['next_steps']))

    def test_invalid_confirmation_shape_requests_review_without_crashing(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'data'
            data.mkdir()
            for name in ('cv_facts', 'preferences'):
                (data / (name + '.json')).write_bytes((ROOT / 'config' / (name + '.example.json')).read_bytes())
            (data / 'profile-confirmation.json').write_text('[]', encoding='utf-8')
            result = self.run_doctor(folder, '--require-profile')
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(json.loads(result.stdout)['profile_status'], 'needs_review')


if __name__ == '__main__':
    unittest.main()
