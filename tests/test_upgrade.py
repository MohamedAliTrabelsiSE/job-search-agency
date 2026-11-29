"""Upgrade/recovery acceptance using isolated fictional v0.3.1-compatible data."""
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import shutil
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from profile import confirm, ready_errors
from state import Store, write_json
from upgrade import MARKER, check, recover, require_supported_version, snapshot, upgrade, verify


class UpgradeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'legacy'
        self.data = self.root / 'data'
        facts = json.loads((ROOT / 'config/cv_facts.example.json').read_text(encoding='utf-8'))
        prefs = json.loads((ROOT / 'config/preferences.example.json').read_text(encoding='utf-8'))
        write_json(self.data / 'cv_facts.json', facts)
        write_json(self.data / 'preferences.json', prefs)
        confirm(self.root, facts['name'])
        write_json(self.data / 'roles.json', {'old-company': {'status': 'applied'}})
        self.card = {'url': 'https://example.test/jobs/one', 'company': 'Fictional Co'}
        store = Store(self.data)
        store.record_application(self.card, 'prepared', {'answers': 'fictional'})
        store.record_application(self.card, 'submitted', {'evidence': 'Fictional confirmation'})
        run_id, run = store.start_run()
        write_json(self.data / 'latest-run.json', {'run_id': run_id, 'folder': str(run)})
        write_json(run / 'team.json', {'schema_version': 1, 'status': 'awaiting_theo'})
        self.pdf = self.root / 'outbox/fictional/resume.pdf'
        self.pdf.parent.mkdir(parents=True)
        self.pdf.write_bytes(b'%PDF-fictional-preservation-fixture\n')

    def non_database_bytes(self, root):
        return {p.relative_to(root).as_posix(): p.read_bytes() for tree in ('data', 'outbox')
                for p in (root / tree).rglob('*') if p.is_file()
                and 'backups' not in p.relative_to(root).parts
                and p.name not in ('storage-version.json', 'agency.sqlite3')}

    def test_check_is_read_only_and_legacy_upgrade_preserves_confirmation(self):
        before = self.non_database_bytes(self.root)
        self.assertEqual(check(self.root)['status'], 'legacy')
        self.assertFalse((self.root / MARKER).exists())
        db_before = (self.data / 'agency.sqlite3').read_bytes()
        result = upgrade(self.root)
        self.assertEqual(result['status'], 'current')
        self.assertEqual(self.non_database_bytes(self.root), before)
        self.assertEqual((self.data / 'agency.sqlite3').read_bytes(), db_before)
        self.assertEqual(ready_errors(self.root), [])
        self.assertEqual(Store(self.data).application(self.card)['status'], 'submitted')
        self.assertEqual(len(Store(self.data).application_history(self.card)), 2)
        self.assertEqual(verify(result['backup'])['source_version'], 0)
        facts = json.loads((self.data / 'cv_facts.json').read_text())
        facts['headline_default'] = 'Changed after upgrade'
        write_json(self.data / 'cv_facts.json', facts)
        self.assertTrue(ready_errors(self.root))

    def test_repeated_upgrade_is_idempotent(self):
        first = upgrade(self.root)
        marker = (self.root / MARKER).read_bytes()
        second = upgrade(self.root)
        self.assertIsNone(second['backup'])
        self.assertEqual((self.root / MARKER).read_bytes(), marker)
        self.assertEqual(len(list((self.data / 'backups').iterdir())), 1)
        self.assertTrue(Path(first['backup']).is_dir())

    def test_recover_retains_history_pointers_and_artifacts_in_new_root(self):
        backup = snapshot(self.root)
        destination = self.base / 'recovered'
        recover(backup, destination)
        self.assertEqual(self.non_database_bytes(destination), self.non_database_bytes(self.root))
        self.assertEqual(ready_errors(destination), [])
        self.assertEqual(Store(destination / 'data').application_history(self.card), Store(self.data).application_history(self.card))
        self.assertFalse((destination / MARKER).exists())
        with self.assertRaises(ValueError):
            recover(backup, self.root)
        with self.assertRaisesRegex(ValueError, 'separate'):
            recover(backup, backup / 'export')
        sibling = backup.parent / 'sibling'
        sibling.mkdir()
        with self.assertRaisesRegex(ValueError, 'separate'):
            recover(backup, sibling / '..' / backup.name / 'export')

    def test_current_snapshot_restores_marker_and_never_nests_backups(self):
        upgrade(self.root)
        backup = snapshot(self.root)
        entries = verify(backup)['files']
        self.assertFalse(any('backups' in Path(item['path']).parts for item in entries))
        destination = self.base / 'recovered'
        recover(backup, destination)
        self.assertEqual(check(destination)['status'], 'current')

    def test_corrupt_missing_unlisted_and_incomplete_backups_fail_before_recovery(self):
        for failure in ('corrupt', 'missing', 'unlisted', 'manifest'):
            with self.subTest(failure=failure):
                backup = snapshot(self.root)
                if failure == 'corrupt':
                    (backup / 'payload/outbox/fictional/resume.pdf').write_bytes(b'corrupt')
                elif failure == 'missing':
                    (backup / 'payload/data/roles.json').unlink()
                elif failure == 'unlisted':
                    (backup / 'payload/data/extra').write_text('unlisted')
                else:
                    (backup / 'manifest.json').unlink()
                destination = self.base / ('failed-' + failure)
                with self.assertRaises((ValueError, OSError)):
                    recover(backup, destination)
                self.assertFalse(destination.exists())

    def test_future_or_malformed_versions_fail_without_creating_backups(self):
        for value in ({'schema_version': 2}, {'schema_version': True}, None, {'schema_version': 0}):
            write_json(self.root / MARKER, value)
            with self.subTest(value=value), self.assertRaises(ValueError):
                upgrade(self.root)
        self.assertFalse((self.data / 'backups').exists())

    def test_marker_guard_is_lightweight_and_profile_future_version_fails_closed(self):
        confirmation = (self.data / 'profile-confirmation.json').read_bytes()
        with patch('upgrade._files', side_effect=AssertionError('must not scan private trees')):
            self.assertEqual(require_supported_version(self.root), 0)
            write_json(self.root / MARKER, {'schema_version': 1})
            self.assertEqual(require_supported_version(self.root), 1)
            self.assertEqual(ready_errors(self.root), [])
            write_json(self.root / MARKER, {'schema_version': 2})
            self.assertTrue(any('Unsupported storage version' in error for error in ready_errors(self.root)))
            facts = json.loads((self.data / 'cv_facts.json').read_text(encoding='utf-8'))
            with self.assertRaisesRegex(ValueError, 'Unsupported storage version'):
                confirm(self.root, facts['name'])
        self.assertEqual((self.data / 'profile-confirmation.json').read_bytes(), confirmation)

    def test_backup_manifest_rejects_traversal_and_future_version(self):
        for path in ('../escape', 'data/../../escape', 'data/C:escape', 'data\\escape', '/data/escape'):
            backup = snapshot(self.root)
            manifest = verify(backup)
            manifest['files'][0]['path'] = path
            write_json(backup / 'manifest.json', manifest)
            with self.subTest(path=path), self.assertRaises(ValueError):
                recover(backup, self.base / 'escaped')
        backup = snapshot(self.root)
        manifest = verify(backup)
        manifest['schema_version'] = 2
        write_json(backup / 'manifest.json', manifest)
        with self.assertRaises(ValueError):
            verify(backup)

    def test_failed_backup_does_not_write_upgrade_marker(self):
        with patch('upgrade.shutil.copy2', side_effect=OSError('fictional copy failure')):
            with self.assertRaises(OSError):
                upgrade(self.root)
        self.assertFalse((self.root / MARKER).exists())
        incomplete = next((self.data / 'backups').iterdir())
        with self.assertRaises(OSError):
            verify(incomplete)

    def test_changed_files_and_invalid_source_data_do_not_upgrade(self):
        original_copy = shutil.copy2
        def changed_copy(source, target):
            result = original_copy(source, target)
            if source.name == 'roles.json':
                source.write_text('{}', encoding='utf-8')
            return result
        with patch('upgrade.shutil.copy2', side_effect=changed_copy):
            with self.assertRaisesRegex(ValueError, 'changed during backup'):
                upgrade(self.root)
        self.assertFalse((self.root / MARKER).exists())
        (self.data / 'roles.json').write_text('{invalid', encoding='utf-8')
        with self.assertRaises(ValueError):
            upgrade(self.root)
        (self.data / 'roles.json').write_text('{}', encoding='utf-8')
        (self.data / 'agency.sqlite3').write_bytes(b'not a database')
        with self.assertRaises(sqlite3.Error):
            upgrade(self.root)
        self.assertFalse((self.root / MARKER).exists())

    def test_sqlite_wal_is_snapshotted_logically(self):
        connection = sqlite3.connect(self.data / 'agency.sqlite3')
        self.addCleanup(connection.close)
        connection.execute('PRAGMA journal_mode=WAL')
        connection.execute("INSERT INTO sources VALUES ('fictional', 'date', 'ok', '{}')")
        connection.commit()
        backup = snapshot(self.root)
        from contextlib import closing
        with closing(sqlite3.connect(backup / 'payload/data/agency.sqlite3')) as restored:
            self.assertEqual(restored.execute('SELECT status FROM sources').fetchone(), ('ok',))
        self.assertFalse(any(item['path'].endswith(('-wal', '-shm')) for item in verify(backup)['files']))

    def test_linked_private_path_is_rejected(self):
        link = self.data / 'linked'
        try:
            link.symlink_to(self.base, target_is_directory=True)
        except OSError:
            self.skipTest('Host does not permit creating test symlinks.')
        with self.assertRaisesRegex(ValueError, 'Linked'):
            upgrade(self.root)

    def test_empty_check_does_not_create_root(self):
        root = self.base / 'missing'
        self.assertEqual(check(root)['file_count'], 0)
        self.assertFalse(root.exists())

    @unittest.skipUnless(os.name == 'nt', 'Windows extended path regression')
    def test_nested_run_backups_support_windows_paths_beyond_max_path(self):
        long_root = self.base / ('long-root-' + 'a' * 60) / ('b' * 60)
        extended = Path('\\\\?\\' + str(long_root))
        shutil.copytree(self.root, extended)
        self.assertTrue(long_root.is_relative_to(self.base))
        self.addCleanup(shutil.rmtree, extended)
        result = upgrade(long_root)
        self.assertEqual(result['status'], 'current')
        backup = Path(result['backup'])
        self.assertGreater(len(str(backup / 'payload/data/profile-confirmation.json')), 260)
        self.assertEqual(verify(backup)['source_version'], 0)
        destination = self.base / 'long-recovered'
        recover(backup, destination)
        self.assertEqual(ready_errors(destination), [])
        self.assertEqual((destination / 'outbox/fictional/resume.pdf').read_bytes(), self.pdf.read_bytes())


if __name__ == '__main__':
    unittest.main()
