#!/usr/bin/env python3
"""Reconstruct the retained WP1316 engine source in a small scratch tree."""
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import verify
from control_additive_fog_units_wp1319 import ROOT
from plan_first_person_native_build_wp1329 import SOURCE
from verify_restoration_manifest_wp1316 import digest

PATCHES = (
    'wp1316-ps3-native-particle-provider.patch',
    'wp1315-ps3-transparent-single-traversal.patch',
    'wp1314-retain-live-cache-entries-at-zero-expiry.patch',
    'wp1313-ps3-exterior-heap-census.patch',
    'wp1301-ps3-weighted-terrain-base.patch',
    'wp1300-ps3-publish-view-depth-unit.patch',
    'wp1253-ps3-shared-constrained-bsa-dds.patch',
    'wp1254-ps3-shared-constrained-bsa-nif.patch',
    'wp1255-ps3-direct-prebuffer-hash.patch',
    'wp1261-ps3-fused-nif-little-endian-read.patch',
    'wp1266-ps3-small-dds-16k-stream-buffer-production.patch',
    'wp1268-ps3-unbuffered-shared-bsa-reader-production.patch',
    'wp1277-ps3-direct-sysfs-shared-read-production.patch',
    'wp1296-ps3-dialogue-info-handoff.patch',
)
PARKED = ('apps/openmw/mwinput/inputmanagerimp.cpp', 'apps/openmw/mwinput/inputmanagerimp.hpp',
          'apps/openmw/mwgui/savegamedialog.cpp')
RESTORATION = ROOT / 'reports/renderer/wp1316-restoration-expected-v2.json'
RESTORATION_SHA = 'f204656dfae179ce7b2acb87dc51f641bd85d3e713e62383c254fbc938eb1ed0'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    if digest(RESTORATION) != RESTORATION_SHA: raise RuntimeError('Protected source manifest changed')
    protected = {r['path']: r['expected_sha256'] for r in json.loads(RESTORATION.read_bytes())['files']}
    if len(protected) != 39: raise RuntimeError('Expected 39 protected originals')
    verify(protected)
    patches = [ROOT / 'overlays/openmw-0.51.0' / p for p in PATCHES]
    names = set(PARKED)
    # Include the unchanged first-person source so the next overlay can be
    # applied to exactly this reviewed engine subset.
    names.add('apps/openmw/mwrender/npcanimation.cpp')
    watched = {**protected, str(RESTORATION): RESTORATION_SHA, str(Path(__file__).resolve()): digest(Path(__file__).resolve())}
    for p in patches:
        watched[str(p)] = digest(p)
        for name in re.findall(r'^\+\+\+ b/([^\r\n\t]+)', p.read_text(), re.MULTILINE):
            if Path(name).is_absolute() or '..' in Path(name).parts: raise RuntimeError('Unexpected patch path')
            names.add(name)
    for name in names: watched[str(SOURCE / name)] = digest(SOURCE / name)
    for name in PARKED:
        p = ROOT / '.cache/wp1183-source-base' / Path(name).name
        watched[str(p)] = digest(p)
    output.mkdir(parents=True)
    tree = output / 'production'
    tree.mkdir()
    subprocess.run(['git', '-C', str(tree), 'init', '-q'], check=True)
    for name in sorted(names):
        for directory in ('original', 'production'):
            dest = output / directory / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SOURCE / name, dest)
    for name in PARKED: shutil.copy2(ROOT / '.cache/wp1183-source-base' / Path(name).name, tree / name)
    for patch in patches:
        command = ['git', '-C', str(tree), '-c', 'core.autocrlf=false', 'apply', '--recount', '--unidiff-zero']
        subprocess.run(command + ['--check', str(patch)], check=True)
        subprocess.run(command + [str(patch)], check=True)
    retained = ROOT / 'artifacts/diagnostics/wp1316-native-particles-nativepack-v2'
    matched = {}
    for name in ('CACHE-BUILD-SHA256SUMS', 'PARTICLE-BUILD-SHA256SUMS', 'TRANSPARENT-BUILD-SHA256SUMS'):
        record = retained / name
        watched[str(record)] = digest(record)
        for line in record.read_text().splitlines():
            expected, path = line.split('  ', 1)
            if path.startswith(str(SOURCE) + '/'):
                relative = str(Path(path).relative_to(SOURCE))
                actual = digest(tree / relative)
                if expected != actual: raise RuntimeError('Retained build-source mismatch: ' + relative)
                matched[relative] = actual
    if len(matched) != 6: raise RuntimeError('Expected all six retained applied-source hashes')
    verify(watched)
    report = dict(work_package='WP-1330', scope='scratch source reconstruction', passed=True,
        source_root=str(SOURCE), production_root=str(tree), protected_original_sha256=protected,
        patches_sha256={str(p): watched[str(p)] for p in patches}, input_sha256=watched,
        retained_build_source_matches=matched, files={name: dict(
            original=str(output / 'original' / name), original_sha256=digest(output / 'original' / name),
            production=str(tree / name), production_sha256=digest(tree / name)) for name in sorted(names)},
        authoritative_inputs_unchanged=True, original_object_reproduction_pending=True)
    (output / 'source-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1330_ENGINE_SOURCE_PREPARED files=' + str(len(names)) + ' retained_hashes=6 originals=39', flush=True)


if __name__ == '__main__':
    main()
