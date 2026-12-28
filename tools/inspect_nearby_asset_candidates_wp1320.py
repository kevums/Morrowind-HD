#!/usr/bin/env python3
"""Inspect the eight models activated before WP1319's first Tri_Box02 rejection."""
import argparse
import hashlib
import json
import mmap
import re
import subprocess
from pathlib import Path

from inspect_esm3_exterior_refs import RECORD_HEADER, subrecords, text

TTY_SHA = 'f1ba0c68656594a7c2961aeb4fabcbf498f25a965bbc22677f5869bc224fb477'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_bytes((json.dumps(data, indent=2) + '\n').encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspector', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--content', type=Path, required=True)
    parser.add_argument('--mesh-root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    binary = args.inspector.resolve(strict=True)
    evidence = args.evidence.resolve(strict=True)
    mesh_root = args.mesh_root.resolve(strict=True)
    output = args.output_root.resolve()
    runner = json.loads((evidence / 'wp1310-runner-result.json').read_bytes())
    assert all(runner[x] is True for x in ['runtime_stopped', 'input_state_restored', 'runtime_collected'])
    tty = evidence / 'TTY.log'
    assert digest(tty) == TTY_SHA
    lines = tty.read_text(errors='strict').splitlines()
    rejection = next(i for i, line in enumerate(lines)
                     if 'OPENMW_PS3_WP1299_REJECTED_LEAF ' in line and ' name=Tri_Box02 ' in line)
    previous = max(i for i in range(rejection) if 'OPENMW_PS3_WP1298_RENDER_PASS ' in lines[i])
    activated = [re.search(r' event=activate id=(.*?) distance=', line)[1]
                 for line in lines[previous + 1:rejection]
                 if 'OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE ' in line and ' event=activate ' in line]
    assert len(activated) == len(set(activated)) == 8
    requested = {name.casefold() for name in activated}
    definitions = {}
    masters = []
    for name in ['Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm']:
        path = args.content / name
        before = digest(path)
        matches = []
        with path.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
            offset = 0
            while offset < len(data):
                kind, size, _, flags = RECORD_HEADER.unpack_from(data, offset)
                start = offset + RECORD_HEADER.size
                offset = start + size
                assert offset <= len(data)
                if kind not in (b'STAT', b'DOOR', b'ACTI', b'LIGH'):
                    continue
                fields = dict(subrecords(data, start, offset))
                record_id = text(fields.get(b'NAME', b'')).casefold()
                if record_id in requested:
                    assert b'MODL' in fields and b'DELE' not in fields
                    entry = {'id': record_id, 'type': kind.decode(), 'model': text(fields[b'MODL']),
                             'master': name, 'record_offset': start - RECORD_HEADER.size, 'record_flags': flags}
                    matches.append(entry)
                    definitions[record_id] = entry
        assert digest(path) == before
        masters.append({'name': name, 'sha256': before, 'matched_definitions': matches})
    assert set(definitions) == requested
    output.mkdir(parents=True, exist_ok=False)
    binaries_before = digest(binary)
    candidates = []
    # Windows extracted paths may differ in case from master model references.
    paths = {str(p.relative_to(mesh_root)).replace('\\', '/').casefold(): p
             for p in mesh_root.rglob('*') if p.is_file()}
    for name in activated:
        entry = definitions[name.casefold()]
        model = entry['model'].replace('\\', '/').casefold()
        source = paths[model]
        assert source.resolve().is_relative_to(mesh_root)
        before = digest(source)
        result = subprocess.run([str(binary), str(source)], capture_output=True, check=True, timeout=60)
        assert digest(source) == before
        parsed = json.loads(result.stdout)
        metadata = output / (name + '.json')
        write(metadata, parsed)
        matches = [block for block in parsed['blocks'] if block.get('name') == 'Tri Box02']
        candidates.append({**entry, 'nif_sha256': before, 'metadata': str(metadata),
                           'metadata_sha256': digest(metadata), 'matching_shape_count': len(matches),
                           'matching_shapes': matches})
    assert digest(binary) == binaries_before and digest(tty) == TTY_SHA
    report = {'work_package': 'WP-1320', 'closed_tty_sha256': TTY_SHA,
              'inspector_sha256': binaries_before, 'rejection_line': rejection + 1,
              'previous_pass_line': previous + 1, 'activation_count': len(activated),
              'masters': masters, 'candidates': candidates,
              'scope': 'Models activated between the preceding captured pass and first named rejection',
              'direct_runtime_parent_identity_proven': False, 'native_renderer_changed': False}
    write(output / 'result.json', report)
    print(json.dumps({'work_package': 'WP-1320', 'candidate_count': len(candidates),
                      'matching_models': [c['model'] for c in candidates if c['matching_shape_count']]}))


if __name__ == '__main__':
    main()
