#!/usr/bin/env python3
"""Capture a complete restoration expectation without changing active inputs."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parked-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Manifest must be new')
    root = Path(__file__).resolve().parents[1]
    source = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
    osg = Path('/home/kevums/.cache/openmw-ps3/wp430-final')
    prior_path = root / 'reports/renderer/wp1316-build-v1-restoration.json'
    prior = json.loads(prior_path.read_text(encoding='utf-8'))
    if prior.get('passed') is not True or len(prior['files']) != 19:
        raise RuntimeError('Expected the verified 19-input restoration baseline')
    expected = {row['path']: {'path': row['path'], 'expected_sha256': row['expected_sha256'],
        'provenance': 'Previously pinned and rechecked after WP1316 V1'} for row in prior['files']}

    def add(path, sha, provenance):
        key = str(path)
        if key in expected and expected[key]['expected_sha256'] != sha:
            raise RuntimeError('Independent restoration expectations disagree: ' + key)
        if key not in expected:
            expected[key] = {'path': key, 'expected_sha256': sha, 'provenance': provenance}

    for path, sha in (
        (osg / 'osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/src/osgPlugins/dds/ReaderWriterDDS.cpp',
         'ed85fb7c5a2a6edb9d7a71fc592c116bf32c91f528c23bce3bbcb2a60437994f'),
        (osg / 'osg/build-ppu/src/osgPlugins/dds/CMakeFiles/osgdb_dds.dir/ReaderWriterDDS.cpp.obj',
         '1ce517e77a6526719b6c629aae1e80d96e9b77f568ecdab4d4e7912df7b33264'),
        (osg / 'osg/build-ppu/lib/libosgdb_dds.a', '813e80b879b00ef1068d5d71435a0d39932e8ea5dc7b8ffd689686e4e929f259'),
        (osg / 'prefix-ppu/lib/libosgdb_dds.a', '813e80b879b00ef1068d5d71435a0d39932e8ea5dc7b8ffd689686e4e929f259'),
    ):
        add(path, sha, 'Original DDS pin in the cumulative WP1269 producer')
    parked = []
    for relative in ('apps/openmw/mwinput/inputmanagerimp.cpp', 'apps/openmw/mwinput/inputmanagerimp.hpp',
                     'apps/openmw/mwgui/savegamedialog.cpp'):
        backup = args.parked_root / Path(relative).name
        sha = digest(backup)
        add(source / relative, sha, 'Byte identity of the active producer\'s durable parked original')
        parked.append({'path': str(backup), 'sha256': sha})

    names = (
        'wp1253-ps3-shared-constrained-bsa-dds.patch', 'wp1254-ps3-shared-constrained-bsa-nif.patch',
        'wp1255-ps3-direct-prebuffer-hash.patch', 'wp1261-ps3-fused-nif-little-endian-read.patch',
        'wp1266-ps3-small-dds-16k-stream-buffer-production.patch',
        'wp1268-ps3-unbuffered-shared-bsa-reader-production.patch',
        'wp1277-ps3-direct-sysfs-shared-read-production.patch', 'wp1296-ps3-dialogue-info-handoff.patch',
    )
    patches = [root / 'overlays/openmw-0.51.0' / name for name in names]
    patch_hashes = {str(path): digest(path) for path in patches}
    relatives = set()
    for patch in patches:
        text = patch.read_text(encoding='utf-8')
        before = re.findall(r'^--- a/(.+)$', text, re.M)
        after = re.findall(r'^\+\+\+ b/(.+)$', text, re.M)
        if not before or before != after or '/dev/null' in text:
            raise RuntimeError('Expected existing-file overlays without rename/delete operations')
        for relative in after:
            if Path(relative).is_absolute() or '..' in Path(relative).parts:
                raise RuntimeError('Overlay path escapes the source root')
            relatives.add(relative)
    snapshots = {relative: (source / relative).read_bytes() for relative in relatives}
    with tempfile.TemporaryDirectory(prefix='openmw-wp1316-restore-expect-') as temporary:
        scratch = Path(temporary)
        for relative, content in snapshots.items():
            target = scratch / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        for reverse, ordered in ((True, reversed(patches)), (False, patches)):
            for patch in ordered:
                command = ['git', '-C', str(scratch), 'apply', '--recount', '--unidiff-zero']
                if reverse:
                    command.append('-R')
                subprocess.run(command + ['--check', str(patch)], check=True)
                subprocess.run(command + [str(patch)], check=True)
            if reverse:
                for relative in relatives:
                    add(source / relative, digest(scratch / relative),
                        'Expected bytes from reversing the active overlay stack in scratch; forward round-trip verified')
            else:
                for relative, content in snapshots.items():
                    if (scratch / relative).read_bytes() != content:
                        raise RuntimeError('Overlay round-trip changed bytes: ' + relative)
    if any((source / relative).read_bytes() != content for relative, content in snapshots.items()) \
            or any(digest(Path(path)) != sha for path, sha in patch_hashes.items()) \
            or any(digest(Path(row['path'])) != row['sha256'] for row in parked):
        raise RuntimeError('Active inputs changed during this read-only observation')
    report = {'work_package': 'WP-1316', 'build_variant': 'V2', 'build_session': 36791,
        'prior_manifest': str(prior_path), 'prior_manifest_sha256': digest(prior_path),
        'expected_input_count': len(expected), 'files': list(expected.values()), 'parked_originals': parked,
        'overlay_hashes': patch_hashes, 'overlay_file_count': len(relatives),
        'active_inputs_unchanged': True, 'scratch_reverse_forward_round_trip_passed': True,
        'restoration_verified': False,
        'scope': 'Temporary producer source/library inputs and original executable; generated engine/RSX objects intentionally advance.'}
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('WP1316_RESTORATION_EXPECTATION_CAPTURED inputs=' + str(len(expected)) + ' active_inputs_unchanged=1')


if __name__ == '__main__':
    main()
