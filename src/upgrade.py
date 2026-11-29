"""Check, snapshot, upgrade and recover private storage without rewriting profiles."""
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import stat
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import quote

from state import write_json

ROOT = Path(__file__).resolve().parents[1]
VERSION = 1
MARKER = 'data/storage-version.json'


def _plain(path):
    """Reject symbolic links and Windows junctions before resolving a root."""
    path = Path(path).absolute()
    for item in (path, *path.parents):
        if item.is_symlink() or (hasattr(item, 'is_junction') and item.is_junction()):
            raise ValueError('Linked paths are unsupported: ' + str(item))
    path = path.resolve()
    # Snapshots add another private-tree prefix. Use Windows extended paths so
    # a valid existing run does not become uncopyable merely by being backed up.
    if os.name == 'nt' and not str(path).startswith('\\\\?\\'):
        text = str(path)
        path = Path('\\\\?\\UNC\\' + text[2:] if text.startswith('\\\\') else '\\\\?\\' + text)
    return path


def _read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _version(value):
    if type(value) is not int or value not in (0, VERSION):
        raise ValueError('Unsupported storage version; use a compatible application.')
    return value


def require_supported_version(root):
    """Read only the layout marker; suitable for workflow entry-point guards."""
    marker_path = _plain(Path(root) / MARKER)
    if not marker_path.exists():
        return 0
    marker = _read(marker_path)
    if not isinstance(marker, dict):
        raise ValueError('Invalid storage version marker.')
    version = _version(marker.get('schema_version'))
    if version == 0:
        raise ValueError('Legacy storage must have no version marker.')
    return version


def _files(root, private=True):
    result = {}
    starts = [root / name for name in ('data', 'outbox')] if private else [root]
    def visit(path):
        _plain(path)
        if not path.exists():
            return
        rel = path.relative_to(root).as_posix()
        if private and (rel == 'data/backups' or rel.startswith('data/backups/')):
            return
        mode = path.stat().st_mode
        if stat.S_ISDIR(mode):
            for child in sorted(path.iterdir()):
                visit(child)
        elif stat.S_ISREG(mode):
            if not (private and path.name in ('agency.sqlite3-wal', 'agency.sqlite3-shm', 'agency.sqlite3-journal')):
                result[rel] = path
        else:
            raise ValueError('Unsupported special file: ' + str(path))
    for start in starts:
        if private and start.exists() and not start.is_dir():
            raise ValueError('Private storage trees must be directories: ' + str(start))
        visit(start)
    return result


def _hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _database_uri(path, read_only=False):
    # Keep the Windows device prefix in the filename, rather than encoding it as
    # a URI authority. Escape its question mark (and any filename # or %) so the
    # SQLite URI parser does not truncate the extended filename.
    uri = 'file:' + quote(str(path), safe='/:\\') if os.name == 'nt' else path.as_uri()
    return uri + ('?mode=ro' if read_only else '')


def _database(path):
    db = sqlite3.connect(_database_uri(path, read_only=True), uri=True)
    try:
        if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise ValueError('SQLite integrity check failed.')
        return db
    except Exception:
        db.close()
        raise


def check(root):
    """Read only: absence of a marker denotes the v0.3.1-compatible format."""
    root = _plain(root)
    if root.exists() and not root.is_dir():
        raise ValueError('Storage root must be a directory.')
    version = require_supported_version(root)
    files = _files(root)
    for name, path in files.items():
        if path.suffix == '.json':
            _read(path)
        if path.name == 'agency.sqlite3':
            _database(path).close()
    return {'schema_version': version, 'status': 'current' if version == VERSION else 'legacy',
            'file_count': len(files), 'upgrade_required': version != VERSION}


def snapshot(root):
    """Copy private trees and use SQLite's backup API for consistent DB contents."""
    root = _plain(root)
    status = check(root)
    files = _files(root)
    before = {name: _hash(path) for name, path in files.items() if path.name != 'agency.sqlite3'}
    backup = root / 'data/backups' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f') + '-' + uuid.uuid4().hex[:8])
    _plain(backup)
    backup.mkdir(parents=True)
    payload = backup / 'payload'
    payload.mkdir()
    entries = []
    for name, source in files.items():
        target = payload / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.name == 'agency.sqlite3':
            db = _database(source)
            try:
                with closing(sqlite3.connect(_database_uri(target), uri=True)) as dest:
                    db.backup(dest)
                    # Standalone backups must not depend on WAL/shm companions.
                    dest.execute('PRAGMA journal_mode=DELETE')
            finally:
                db.close()
        else:
            shutil.copy2(source, target)
        entries.append({'path': name, 'size': target.stat().st_size, 'sha256': _hash(target)})
    after_files = _files(root)
    after = {name: _hash(path) for name, path in after_files.items() if path.name != 'agency.sqlite3'}
    if before != after or set(files) != set(after_files):
        raise ValueError('Private files changed during backup; stop workflows and retry. Incomplete backup retained.')
    manifest = {'schema_version': VERSION, 'source_version': status['schema_version'],
                'created_at': datetime.now(timezone.utc).isoformat(), 'files': entries}
    # The manifest is the completion marker; failures above cannot be recovered.
    write_json(backup / 'manifest.json', manifest)
    verify(backup)
    return backup


def verify(backup):
    backup = _plain(backup)
    _plain(backup / 'manifest.json')
    manifest = _read(backup / 'manifest.json')
    if not isinstance(manifest, dict) or manifest.get('schema_version') != VERSION or type(manifest.get('schema_version')) is not int:
        raise ValueError('Unsupported backup manifest version.')
    _version(manifest.get('source_version'))
    entries = manifest.get('files')
    if not isinstance(entries, list):
        raise ValueError('Invalid backup file inventory.')
    if not (backup / 'payload').is_dir():
        raise ValueError('Backup payload is missing.')
    actual = _files(backup / 'payload', private=False)
    seen = set()
    for item in entries:
        if not isinstance(item, dict) or not isinstance(item.get('path'), str):
            raise ValueError('Invalid backup entry.')
        name = item['path']
        parts = PurePosixPath(name).parts
        if (not parts or parts[0] not in ('data', 'outbox') or len(parts) < 2
                or '\\' in name or ':' in name or '..' in parts or name != '/'.join(parts)
                or name == 'data/backups' or name.startswith('data/backups/') or name.casefold() in seen):
            raise ValueError('Unsafe or duplicate backup path.')
        seen.add(name.casefold())
        path = actual.get(name)
        if (path is None or type(item.get('size')) is not int or path.stat().st_size != item['size']
                or _hash(path) != item.get('sha256')):
            raise ValueError('Backup is incomplete or corrupt: ' + name)
    if set(actual) != {item['path'] for item in entries}:
        raise ValueError('Backup has unlisted files.')
    status = check(backup / 'payload')
    if status['schema_version'] != manifest['source_version']:
        raise ValueError('Backup version differs from manifest.')
    return manifest


def upgrade(root):
    root = _plain(root)
    status = check(root)
    if not status['upgrade_required']:
        return dict(status, backup=None)
    backup = snapshot(root)
    write_json(root / MARKER, {'schema_version': VERSION, 'upgraded_at': datetime.now(timezone.utc).isoformat(),
                               'backup': backup.relative_to(root).as_posix()})
    return dict(check(root), backup=str(backup))


def recover(backup, destination):
    """Export verified bytes to a new empty root; never overwrite active state."""
    backup = _plain(backup)
    manifest = verify(backup)
    destination = _plain(destination)
    if destination == backup or backup in destination.parents or destination in backup.parents:
        raise ValueError('Recovery destination must be separate from the backup tree.')
    if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
        raise ValueError('Recovery requires a new or empty destination root.')
    destination.mkdir(parents=True, exist_ok=True)
    for item in manifest['files']:
        target = destination / item['path']
        _plain(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as output, (backup / 'payload' / item['path']).open('rb') as source:
            shutil.copyfileobj(source, output)
        if _hash(target) != item['sha256']:
            raise ValueError('Recovery copy failed verification; partial destination retained.')
    check(destination)
    return {'destination': str(destination), 'file_count': len(manifest['files']),
            'schema_version': manifest['source_version']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('check', 'snapshot', 'upgrade'):
        commands.add_parser(name)
    recovery = commands.add_parser('recover')
    recovery.add_argument('--backup', type=Path, required=True)
    recovery.add_argument('--destination', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'recover':
            result = recover(args.backup, args.destination)
        elif args.command == 'snapshot':
            result = {'backup': str(snapshot(args.root))}
        else:
            result = globals()[args.command](args.root)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        parser.exit(2, 'Storage operation failed: ' + str(exc) + '\n')


if __name__ == '__main__':
    main()
