"""Private, expiring operator attestations of employer eligibility evidence.

Recording is not acceptance. This module does not contact employers or run models.
"""
import argparse
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
import uuid

from eligibility import assess, countries
from evidence import positive_claim_text
from state import write_json

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {'visa_sponsorship', 'relocation_assistance', 'remote_countries', 'work_locations'}
MAX_AGE = timedelta(days=7)


def _now():
    return datetime.now(timezone.utc)


def _timestamp(value):
    try:
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.tzinfo is None:
            raise ValueError('A timezone is required')
        return parsed.astimezone(timezone.utc)
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError('Use an ISO-8601 timestamp with an explicit timezone') from exc


def normalized_url(value):
    if not isinstance(value, str):
        raise ValueError('Evidence requires the original HTTP(S) job URL')
    parts = urlsplit(value.strip())
    if parts.scheme.lower() not in {'http', 'https'} or not parts.hostname or parts.username or parts.password:
        raise ValueError('Evidence requires the original HTTP(S) job URL')
    query = [(key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True)
             if not key.lower().startswith('utm_')]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip('/') or '/',
                       urlencode(sorted(query)), ''))


def ad_digest(card, path_kind=None):
    original = {key: card.get(key) or '' for key in ('company', 'title', 'location')}
    original['description'] = card.get('description') or card.get('excerpt') or ''
    original['path'] = path_kind or card.get('path') or 'worldwide'
    return hashlib.sha256(json.dumps(original, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def _store(root):
    return Path(root) / 'data/employer-evidence.json'


def load_records(path):
    """Read only the named private store; missing stores contain no evidence."""
    path = Path(path)
    if not path.exists():
        return []
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict) or value.get('schema_version') != 1 or not isinstance(value.get('entries'), list):
        raise ValueError('Invalid employer evidence store: expected schema_version 1 and entries list')
    records = value['entries']
    ids = set()
    for record in records:
        if (not isinstance(record, dict) or not record.get('id') or record['id'] in ids
                or record.get('field') not in FIELDS
                or record.get('status') not in {'unreviewed', 'accepted', 'rejected'}
                or not isinstance(record.get('history'), list)):
            raise ValueError('Invalid or duplicate employer evidence record')
        ids.add(record['id'])
    return records


def _save(root, records):
    write_json(_store(root), {'schema_version': 1, 'entries': records})


def record_evidence(root, card, field, quote, source, observed_at=None):
    """Store the supplied source text exactly, initially unusable for promotion."""
    if field not in FIELDS:
        raise ValueError('Unsupported eligibility evidence field')
    if not isinstance(quote, str) or not quote.strip() or not isinstance(source, str) or not source.strip():
        raise ValueError('An exact nonempty source quote and observed source reference are required')
    observed = _timestamp(observed_at) if observed_at is not None else _now()
    if observed > _now():
        raise ValueError('Evidence observation cannot be in the future')
    record = {'id': uuid.uuid4().hex, 'job_url': normalized_url(card.get('url') or ''),
              'ad_digest': ad_digest(card), 'field': field, 'quote': quote, 'source': source,
              'observed_at': observed.isoformat(), 'recorded_at': _now().isoformat(),
              'status': 'unreviewed', 'reviewer': None, 'reviewed_at': None,
              'reason': None, 'history': []}
    records = load_records(_store(root))
    records.append(record)
    _save(root, records)
    return copy.deepcopy(record)


def review_evidence(root, record_id, decision, reviewer, reason):
    """Record an operator's source review or later revocation, retaining history."""
    if decision not in {'accepted', 'rejected'}:
        raise ValueError('Review decision must be accepted or rejected')
    if not isinstance(reviewer, str) or not reviewer.strip() or not isinstance(reason, str) or not reason.strip():
        raise ValueError('Actual reviewer identity and source-review reason are required')
    records = load_records(_store(root))
    record = next((item for item in records if item['id'] == record_id), None)
    if record is None:
        raise ValueError('Unknown employer evidence ID')
    event = {'status': decision, 'reviewer': reviewer, 'reason': reason, 'reviewed_at': _now().isoformat()}
    record.update(event)
    record['history'].append(copy.deepcopy(event))
    _save(root, records)
    return copy.deepcopy(record)


def _invalid_reason(record, card, path_kind):
    if record.get('status') != 'accepted':
        return 'not accepted'
    required_text = ('id', 'job_url', 'ad_digest', 'quote', 'source', 'observed_at',
                     'recorded_at', 'reviewer', 'reviewed_at', 'reason')
    if any(not isinstance(record.get(key), str) or not record[key].strip() for key in required_text):
        return 'incomplete source review'
    if record.get('ad_digest') != ad_digest(card, path_kind):
        return 'original ad changed'
    if record.get('field') not in FIELDS or not record.get('reviewer') or not record.get('reason'):
        return 'incomplete source review'
    try:
        observed = _timestamp(record['observed_at'])
        reviewed = _timestamp(record['reviewed_at'])
        recorded = _timestamp(record['recorded_at'])
        current = _now()
        if observed > current or reviewed > current or recorded > current or reviewed < observed or recorded < observed:
            return 'invalid observation/review time'
        if current - observed >= MAX_AGE:
            return 'expired source observation'
    except (KeyError, ValueError):
        return 'invalid evidence timestamp'
    if any(not isinstance(record.get(key), str) or not record[key].strip() for key in ('quote', 'source')):
        return 'missing source text/reference'
    if not record.get('history') or record['history'][-1] != {
            key: record.get(key) for key in ('status', 'reviewer', 'reason', 'reviewed_at')}:
        return 'review history does not attest current acceptance'
    return None


def _snapshot(record):
    return {key: record[key] for key in ('id', 'job_url', 'ad_digest', 'field', 'quote', 'source',
            'observed_at', 'recorded_at', 'status', 'reviewer', 'reviewed_at', 'reason')}


def _with_quotes(card, quotes):
    amended = copy.deepcopy(card)
    amended['description'] = (card.get('description') or card.get('excerpt') or '') + '\n' + '\n'.join(quotes)
    return amended


def assess_with_records(card, prefs, path_kind, records):
    """Assess copies, field by field; never rewrite the saved original ad."""
    original = assess(card, prefs, path_kind)
    result = copy.deepcopy(original)
    result['verification_evidence'] = []
    result['verification_notes'] = []
    if not records:
        return result
    try:
        job_url = normalized_url(card.get('url') or '')
    except ValueError:
        result['verification_notes'].append('Evidence cannot be bound without an original job URL.')
        return result
    accepted = []
    for record in records:
        if record.get('job_url') != job_url:
            continue
        problem = _invalid_reason(record, card, path_kind)
        if problem:
            result['verification_notes'].append(f"Evidence {record.get('id')}: {problem}; not used.")
        else:
            accepted.append(record)
    if not accepted:
        return result
    result['verification_evidence'] = [_snapshot(record) for record in accepted]
    quotes = {field: [record['quote'] for record in accepted if record['field'] == field] for field in FIELDS}
    # A quote labelled relocation assistance cannot supply sponsorship or a
    # country permission even if it happens to mention either in its prose.
    for field in ('visa_sponsorship', 'relocation_assistance'):
        if quotes[field]:
            result[field] = assess(_with_quotes(card, quotes[field]), prefs, path_kind)[field]
    if path_kind == 'worldwide':
        geography = assess(_with_quotes(card, quotes['remote_countries']), prefs, path_kind)
        result['status'] = geography['status']
        result['reasons'] = geography['reasons']
        result['evidence'] = geography['evidence']
    else:
        amended = _with_quotes(card, quotes['visa_sponsorship'])
        # Only an unknown original hiring location can be filled. Never replace
        # a known location or treat a remote-country quote as a relocation offer.
        locations = countries(card.get('location') or '')
        scopes = [countries(positive_claim_text(quote)) for quote in quotes['work_locations']]
        supplied = set.intersection(*scopes) if scopes else set()
        if any(not scope for scope in scopes) or (scopes and not set.intersection(*scopes)):
            result['verification_notes'].append('Conflicting or unrecognized hiring location evidence requires verification.')
        if not locations and supplied:
            amended['location'] = ', '.join(sorted(supplied))
            result['work_locations'] = sorted(supplied)
        elif supplied and locations and supplied != locations:
            result['verification_notes'].append('Conflicting hiring location evidence requires verification.')
        checked = assess(amended, prefs, path_kind)
        result['status'] = checked['status']
        result['reasons'] = checked['reasons']
        result['evidence'] = checked['evidence']
    # Explicit original restrictions remain authoritative even when later
    # positive quotes would otherwise mask a denial in the heuristic parser.
    if original['status'] == 'excluded':
        result['status'] = 'excluded'
        result['reasons'] = original['reasons']
        result['verification_notes'].append('Original ad exclusion remains; reviewed evidence cannot override it.')
    conflicts = [field for field in ('visa_sponsorship', 'relocation_assistance') if result[field] == 'conflicting']
    if conflicts:
        result['verification_notes'].append('Conflicting evidence: ' + ', '.join(conflicts))
    if (conflicts or any('Conflicting' in note for note in result['verification_notes'])) and result['status'] != 'excluded':
        result['status'] = 'needs_verification'
        result['reasons'].append('Resolve conflicting employer evidence before application drafting.')
    return result


def check_packet_evidence(card, prefs, path_kind, records):
    """Reject stale/revoked/changed evidence attached to a drafting packet."""
    attached = (card.get('eligibility') or {}).get('verification_evidence') or []
    if not attached:
        # Newly reviewed evidence can contradict an ad that originally needed
        # no supplementary evidence. Such a packet must be held as well.
        if not records:
            return
        job_url = normalized_url(card.get('url') or '')
        if not any(record.get('job_url') == job_url and not _invalid_reason(record, card, path_kind)
                   for record in records):
            return
    by_id = {record['id']: record for record in records}
    for used in attached:
        record = by_id.get(used.get('id'))
        if record is None or _invalid_reason(record, card, path_kind) or _snapshot(record) != used:
            raise ValueError('Employer evidence changed, expired or was revoked; reassess and prepare a new packet.')
        if record['job_url'] != normalized_url(card.get('url') or ''):
            raise ValueError('Employer evidence belongs to another job URL.')
    checked = assess_with_records(card, prefs, path_kind, records)
    if checked['status'] != 'eligible':
        raise ValueError('Current reviewed employer evidence no longer establishes eligibility.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    commands = parser.add_subparsers(dest='command', required=True)
    record = commands.add_parser('record')
    record.add_argument('--card', type=Path, required=True)
    record.add_argument('--field', choices=sorted(FIELDS), required=True)
    record.add_argument('--quote-file', type=Path, required=True)
    record.add_argument('--source', required=True)
    record.add_argument('--observed-at')
    review = commands.add_parser('review')
    review.add_argument('--id', required=True)
    review.add_argument('--decision', choices=['accepted', 'rejected'], required=True)
    review.add_argument('--reviewer', required=True)
    review.add_argument('--reason', required=True)
    commands.add_parser('show')
    args = parser.parse_args(argv)
    try:
        if args.command == 'record':
            result = record_evidence(args.root, json.loads(args.card.read_text(encoding='utf-8')),
                                     args.field, args.quote_file.read_text(encoding='utf-8'), args.source,
                                     args.observed_at)
        elif args.command == 'review':
            result = review_evidence(args.root, args.id, args.decision, args.reviewer, args.reason)
        else:
            result = load_records(_store(args.root))
    except (OSError, ValueError) as exc:
        parser.exit(2, str(exc) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
