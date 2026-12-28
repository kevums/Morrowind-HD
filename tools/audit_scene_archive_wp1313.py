#!/usr/bin/env python3
"""Verify that the isolated archive changes only scene.cpp.obj; optionally prune it."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def members(path):
    data = path.read_bytes()
    if data[:8] != b'!<arch>\n':
        raise ValueError('Expected ordinary GNU ar archive')
    cursor, strings, result = 8, b'', []
    while cursor < len(data):
        header = data[cursor:cursor + 60]
        if len(header) != 60 or header[58:60] != b'`\n':
            raise ValueError('Invalid archive header')
        size = int(header[48:58])
        name = header[:16].decode('ascii').strip()
        body = data[cursor + 60:cursor + 60 + size]
        if len(body) != size:
            raise ValueError('Truncated member')
        cursor += 60 + size + size % 2
        if name == '//':
            strings = body
            continue
        if name in ('/', '/SYM64/'):
            continue
        if name.startswith('/'):
            start = int(name[1:])
            end = strings.index(b'/\n', start)
            name = strings[start:end].decode('utf-8')
        else:
            name = name.removesuffix('/')
        result.append({'name': name, 'bytes': size, 'sha256': digest(body)})
    if cursor != len(data):
        raise ValueError('Trailing archive bytes')
    return digest(data), result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--original', type=Path, required=True)
    p.add_argument('--nativepack', type=Path, required=True)
    p.add_argument('--prune-verified-candidate', action='store_true')
    args = p.parse_args()
    candidate = args.nativepack.resolve() / 'libopenmw-lib.a'
    report_path = candidate.parent / 'scene-archive-audit.json'
    if report_path.exists() or args.original.resolve() == candidate:
        p.error('Need separate original and a new report')
    link = json.loads((candidate.parent / 'relink-identity.json').read_text(encoding='utf-8'))
    old_sha, old = members(args.original)
    new_sha, new = members(candidate)
    expected_originals = [sha for name, sha in link['authoritative_inputs_unchanged'].items()
                          if name.endswith('/apps/openmw/libopenmw-lib.a')]
    if expected_originals != [old_sha]:
        raise RuntimeError('Original archive identity changed')
    if new_sha != link['candidate_archive_sha256'] or [r['name'] for r in old] != [r['name'] for r in new]:
        raise RuntimeError('Archive identities differ')
    changed = [(a, b) for a, b in zip(old, new) if a != b]
    if len(changed) != 1 or changed[0][0]['name'] != 'scene.cpp.obj' or changed[0][1]['sha256'] != link['candidate_object_sha256']:
        raise RuntimeError('Unexpected archive member change')
    report = {'work_package': 'WP-1313', 'passed': True, 'original_archive_sha256': old_sha,
              'candidate_archive_sha256': new_sha, 'members': len(old),
              'unchanged_members': len(old) - 1, 'changed_member': {'before': changed[0][0], 'after': changed[0][1]},
              'verified_intermediate_pruned': args.prune_verified_candidate}
    # This is one verified generated file, never a recursive cleanup.
    if args.prune_verified_candidate:
        candidate.unlink()
    report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
