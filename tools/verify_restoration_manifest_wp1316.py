#!/usr/bin/env python3
"""Verify the expanded WP1316 source/library restoration before finalization."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Restoration report must be new')
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    entries = manifest['files']
    if manifest.get('work_package') != 'WP-1316' or manifest.get('expected_input_count') != 39 \
            or len(entries) != 39 or len({row['path'] for row in entries}) != 39 \
            or manifest.get('scratch_reverse_forward_round_trip_passed') is not True:
        parser.error('Expected the complete, independently checked WP1316 restoration manifest')
    checks = []
    for row in entries:
        if not re.fullmatch(r'[0-9a-f]{64}', row['expected_sha256']):
            parser.error('Malformed expected hash')
        path = Path(row['path'])
        actual = digest(path) if path.is_file() else None
        checks.append({**row, 'actual_sha256': actual, 'passed': actual == row['expected_sha256']})
    report = {'work_package': 'WP-1316', 'manifest': str(args.manifest), 'manifest_sha256': digest(args.manifest),
        'files': checks, 'passed': all(row['passed'] for row in checks),
        'verified_input_count': sum(row['passed'] for row in checks),
        'engine_and_rsx_generated_objects_intentionally_advance': True}
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('WP1316_FULL_RESTORATION passed=' + str(int(report['passed'])) +
        ' inputs=' + str(report['verified_input_count']) + '/39')
    for row in checks:
        if not row['passed']:
            print('WP1316_RESTORATION_MISMATCH ' + row['path'])
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
