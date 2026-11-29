"""Fictional source attestations; no network, model execution or submissions."""
import copy
from datetime import datetime, timedelta, timezone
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
from verification import (ad_digest, assess_with_records, check_packet_evidence,
                          load_records, main, record_evidence, review_evidence)


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = self.root / 'data/employer-evidence.json'
        self.card = {'company': 'Fictional Employer', 'title': 'Python Engineer',
                     'location': 'Berlin, Germany', 'description': 'Required: Python. Relocation assistance offered.',
                     'path': 'relocation', 'url': 'https://example.com/jobs/123'}
        self.prefs = {'current_country': 'Egypt', 'needs_visa_sponsorship': True, 'places': ['Germany']}

    def record(self, field='visa_sponsorship', quote='We sponsor work visas.', observed_at=None):
        return record_evidence(self.root, self.card, field, quote,
                               'https://example.com/employer-reply/123', observed_at)

    def accept(self, record):
        return review_evidence(self.root, record['id'], 'accepted', 'Fictional Operator',
                               'Read original employer response and confirmed applicability to this role.')

    def assess(self):
        return assess_with_records(self.card, self.prefs, self.card['path'], load_records(self.store))

    def packet(self):
        result = copy.deepcopy(self.card)
        result['eligibility'] = self.assess()
        return result

    def test_record_is_unreviewed_and_cannot_promote(self):
        original = copy.deepcopy(self.card)
        record = self.record(quote='  We sponsor work visas.\n')
        self.assertEqual(record['quote'], '  We sponsor work visas.\n')
        self.assertEqual(record['status'], 'unreviewed')
        self.assertEqual(record['history'], [])
        result = self.assess()
        self.assertEqual(result['status'], 'needs_verification')
        self.assertEqual(result['verification_evidence'], [])
        self.assertTrue(result['verification_notes'])
        self.assertEqual(self.card, original)
        self.assertNotEqual(record['id'], self.record()['id'])

    def test_overlapping_locations_keep_the_narrowest_confirmed_scope(self):
        self.card['location'] = ''
        self.card['description'] = 'Required: Python. We sponsor work visas.'
        self.accept(self.record(field='work_locations', quote='This role is in Germany or Canada.'))
        self.accept(self.record(field='work_locations', quote='This role is in Canada only.'))
        result = self.assess()
        self.assertEqual(result['work_locations'], ['canada'])
        self.assertEqual(result['status'], 'excluded')

    def test_accepted_sponsorship_resolves_unknown_without_ad_mutation(self):
        original = copy.deepcopy(self.card)
        accepted = self.accept(self.record())
        result = self.assess()
        self.assertEqual(result['status'], 'eligible')
        self.assertEqual(result['visa_sponsorship'], 'offered')
        self.assertEqual(result['relocation_assistance'], 'offered')
        self.assertEqual(result['verification_evidence'][0]['id'], accepted['id'])
        self.assertEqual(result['verification_evidence'][0]['source'], accepted['source'])
        self.assertEqual(result['verification_evidence'][0]['reviewer'], 'Fictional Operator')
        self.assertEqual(self.card, original)
        check_packet_evidence(self.packet(), self.prefs, 'relocation', load_records(self.store))

    def test_relocation_field_cannot_assert_sponsorship_even_in_mixed_quote(self):
        self.accept(self.record('relocation_assistance', 'Relocation assistance and visa sponsorship offered.'))
        result = self.assess()
        self.assertEqual(result['status'], 'needs_verification')
        self.assertEqual(result['visa_sponsorship'], 'unknown')
        self.assertEqual(result['relocation_assistance'], 'offered')

    def test_original_explicit_denial_is_never_overridden(self):
        self.card['description'] += ' No visa sponsorship.'
        self.accept(self.record())
        result = self.assess()
        self.assertEqual(result['status'], 'excluded')
        self.assertEqual(result['visa_sponsorship'], 'conflicting')
        self.assertTrue(any('Original ad exclusion' in note for note in result['verification_notes']))

    def test_conflicting_accepted_sources_cannot_promote(self):
        self.accept(self.record())
        self.accept(self.record(quote='No visa sponsorship.'))
        result = self.assess()
        self.assertNotEqual(result['status'], 'eligible')
        self.assertEqual(result['visa_sponsorship'], 'conflicting')
        self.assertTrue(any('Conflicting' in note for note in result['verification_notes']))

    def test_expiry_from_observation_cannot_be_refreshed_by_review(self):
        old = datetime.now(timezone.utc) - timedelta(days=8)
        self.accept(self.record(observed_at=old.isoformat()))
        result = self.assess()
        self.assertEqual(result['status'], 'needs_verification')
        self.assertEqual(result['verification_evidence'], [])
        self.assertTrue(any('expired' in note for note in result['verification_notes']))

    def test_packet_rejects_expiry_changed_ad_revocation_and_removed_record(self):
        accepted = self.accept(self.record())
        packet = self.packet()
        records = load_records(self.store)
        changed = copy.deepcopy(packet)
        changed['description'] += ' New requirement.'
        with self.assertRaises(ValueError):
            check_packet_evidence(changed, self.prefs, 'relocation', records)
        with patch('verification._now', return_value=datetime.now(timezone.utc) + timedelta(days=8)):
            with self.assertRaises(ValueError):
                check_packet_evidence(packet, self.prefs, 'relocation', records)
        with self.assertRaises(ValueError):
            check_packet_evidence(packet, self.prefs, 'relocation', [])
        review_evidence(self.root, accepted['id'], 'rejected', 'Fictional Operator', 'Employer withdrew the offer of sponsorship.')
        records = load_records(self.store)
        with self.assertRaises(ValueError):
            check_packet_evidence(packet, self.prefs, 'relocation', records)
        self.assertEqual([event['status'] for event in records[0]['history']], ['accepted', 'rejected'])
        self.assertEqual(self.assess()['status'], 'needs_verification')

    def test_packet_rechecks_preferences_and_new_conflicting_evidence(self):
        self.accept(self.record())
        packet = self.packet()
        with self.assertRaises(ValueError):
            check_packet_evidence(packet, dict(self.prefs, places=['Canada']), 'relocation', load_records(self.store))
        self.accept(self.record(quote='No visa sponsorship.'))
        with self.assertRaises(ValueError):
            check_packet_evidence(packet, self.prefs, 'relocation', load_records(self.store))

    def test_changed_ad_stays_stale_but_retrieval_metadata_does_not(self):
        self.accept(self.record())
        before = ad_digest(self.card)
        self.card.update(retrieved_at='later', decision='needs_verification', score=15)
        self.assertEqual(ad_digest(self.card), before)
        self.assertEqual(self.assess()['status'], 'eligible')
        self.card['title'] = 'Different opening'
        result = self.assess()
        self.assertEqual(result['status'], 'needs_verification')
        self.assertTrue(any('ad changed' in note for note in result['verification_notes']))

    def test_remote_permission_and_original_restriction(self):
        self.card.update(location='Remote', path='worldwide', description='Required: Python.')
        self.accept(self.record('remote_countries', 'You may work from anywhere in the world.'))
        self.assertEqual(self.assess()['status'], 'eligible')
        self.card['description'] = 'Required: Python. Applicants must be based in Canada.'
        self.accept(self.record('remote_countries', 'You may work from anywhere in the world.'))
        self.assertEqual(self.assess()['status'], 'excluded')

    def test_unknown_hiring_location_requires_positive_consistent_quotes(self):
        self.card['location'] = ''
        self.accept(self.record())
        self.accept(self.record('work_locations', 'This role is in Germany.'))
        self.assertEqual(self.assess()['status'], 'eligible')
        self.accept(self.record('work_locations', 'This role is in Canada.'))
        self.assertEqual(self.assess()['status'], 'needs_verification')

    def test_negative_hiring_location_cannot_supply_positive_location(self):
        self.card['location'] = ''
        self.accept(self.record())
        self.accept(self.record('work_locations', 'This role is not in Germany.'))
        self.assertEqual(self.assess()['status'], 'needs_verification')

    def test_url_binding_preserves_distinct_openings_and_ignores_tracking(self):
        self.accept(self.record())
        self.card['url'] += '?utm_source=fixture#section'
        self.assertEqual(self.assess()['status'], 'eligible')
        packet = self.packet()
        packet['url'] = 'https://example.com/jobs/other'
        with self.assertRaises(ValueError):
            check_packet_evidence(packet, self.prefs, 'relocation', load_records(self.store))
        self.card['url'] = 'https://example.com/jobs/other'
        self.assertEqual(self.assess()['status'], 'needs_verification')

    def test_cli_record_review_show_round_trip(self):
        card = self.root / 'card.json'
        quote = self.root / 'quote.txt'
        card.write_text(json.dumps(self.card), encoding='utf-8')
        quote.write_text('We sponsor work visas.\n', encoding='utf-8')
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(['--root', str(self.root), 'record', '--card', str(card), '--field',
                                   'visa_sponsorship', '--quote-file', str(quote), '--source', 'fictional reply']), 0)
            record = load_records(self.store)[0]
            self.assertEqual(main(['--root', str(self.root), 'review', '--id', record['id'], '--decision',
                                   'accepted', '--reviewer', 'Fictional Operator', '--reason', 'Read source.']), 0)
            self.assertEqual(main(['--root', str(self.root), 'show']), 0)
        self.assertEqual(self.assess()['status'], 'eligible')

    def test_invalid_inputs_and_invalid_store_fail_closed(self):
        self.assertEqual(load_records(self.store), [])
        for field, quote, source in [('skills', 'text', 'source'), ('visa_sponsorship', '', 'source'),
                                     ('visa_sponsorship', 'text', '')]:
            with self.assertRaises(ValueError):
                record_evidence(self.root, self.card, field, quote, source)
        with self.assertRaises(ValueError):
            self.record(observed_at='2026-01-01')
        with self.assertRaises(ValueError):
            self.record(observed_at=(datetime.now(timezone.utc) + timedelta(days=1)).isoformat())
        self.record()
        with self.assertRaises(ValueError):
            review_evidence(self.root, 'missing', 'accepted', 'Operator', 'Read source')
        self.store.write_text('{"schema_version": 2, "entries": []}', encoding='utf-8')
        with self.assertRaises(ValueError):
            load_records(self.store)


if __name__ == '__main__':
    unittest.main()
