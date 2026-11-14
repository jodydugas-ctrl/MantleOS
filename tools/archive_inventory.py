"""Verify explicitly inventoried historical data without executing archived code."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import re

MANIFEST = 'archives/ARCHIVE-FILES.json'


def _check_entry(entry, rel_name, project_error):
    if entry.is_symlink() or (getattr(entry.stat(follow_symlinks=False), 'st_file_attributes', 0) & 0x400):
        raise project_error('Source symlinks/reparse points are refused: ' + rel_name)


def _hash_one(item):
    name, path = item
    with path.open('rb') as stream:
        return name, hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root, *, require_reviewed=False):
    from project_files import ProjectError, read_json, relative, safe_path
    root = Path(root).resolve()
    manifest_path = safe_path(root, MANIFEST)
    record = read_json(manifest_path)
    if (record.get('schema') != 'mantle.archive-files/1'
            or not isinstance(record.get('files'), dict)
            or record.get('review_status') not in ('PENDING', 'PUBLIC_REVIEWED')):
        raise ProjectError('Invalid archive inventory')
    if require_reviewed and record['review_status'] != 'PUBLIC_REVIEWED':
        raise ProjectError('Public archive review is pending')
    expected_pins = record['files']
    for name, pin in expected_pins.items():
        relative(name)
        if (not name.startswith('archives/') or name == MANIFEST
                or any(p.lower() == '.git' for p in name.split('/'))
                or not isinstance(pin, str) or not re.fullmatch('[0-9a-f]{64}', pin)):
            raise ProjectError('Unsafe archive inventory entry')

    archives_dir = safe_path(root, 'archives')
    observed_files: dict[str, Path] = {}

    def walk(dirpath: Path, prefix: str):
        with os.scandir(dirpath) as it:
            entries = sorted(it, key=lambda e: e.name)
        for entry in entries:
            rel_name = f'{prefix}/{entry.name}'
            _check_entry(entry, rel_name, ProjectError)
            if entry.is_dir(follow_symlinks=False):
                walk(Path(entry.path), rel_name)
            elif entry.is_file(follow_symlinks=False):
                observed_files[rel_name] = Path(entry.path)
            else:
                raise ProjectError('Unsafe archive entry: ' + rel_name)

    walk(archives_dir, 'archives')
    for name in expected_pins:
        if name not in observed_files:
            raise ProjectError('Missing archive file: ' + name)
    if set(observed_files) != set(expected_pins) | {MANIFEST}:
        raise ProjectError('Archive has missing or unlisted files')

    to_hash = [(name, observed_files[name]) for name in expected_pins]
    result = {}
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4), thread_name_prefix='archive-sha') as pool:
        for name, actual in pool.map(_hash_one, to_hash):
            pin = expected_pins[name]
            if actual != pin:
                raise ProjectError('Modified archive file: ' + name)
            result[name] = pin
    result[MANIFEST] = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--reviewed', action='store_true')
    args = parser.parse_args()
    try:
        result = inventory(args.project, require_reviewed=args.reviewed)
        print('Archive integrity PASS:', len(result), 'files; no code executed')
        return 0
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, str(error)+'\n')


if __name__ == '__main__':
    raise SystemExit(main())
