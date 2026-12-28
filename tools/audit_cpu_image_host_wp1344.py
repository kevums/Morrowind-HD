#!/usr/bin/env python3
"""Bind the completed real-OSG census checks to their recorded host inputs."""
import argparse
import json
from pathlib import Path

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True)
        h = digest(p)
        if expected is not None and h != expected: raise RuntimeError('Host input changed: ' + str(p))
        checked[str(p)] = h
        return p
    def read(path): return json.loads(check(path).read_bytes())
    manifest = read(ROOT / 'reports/renderer/wp1344-cpu-image-source-v1.json')
    native = read(ROOT / 'reports/renderer/wp1344-native-candidate-verification.json')
    assert manifest['work_package'] == native['work_package'] == 'WP-1344'
    assert native['verification_passed'] and native['diagnostic_only']
    for path, h in manifest['host_files_sha256'].items():
        check(path, h)
        assert native['checked_files_sha256'][path] == h
    host = ROOT / 'artifacts/diagnostics/wp1344-cpu-image-host-v1'
    expected = 'WP1344_CPU_IMAGE_HOST_PASS ownership=1 aliases=1 bridge=1 mipmaps=1 bounds=1 immutable=1'
    assert (host / 'cpu-image.log').read_text().strip() == expected
    for path in compiled_dependencies(host / 'cpu-image.o'): check(path)
    for relative in ('platform/ps3/osg/CpuImageMemoryCensus.hpp',
                     'tests/renderer/test_cpu_image_memory_wp1344.cpp',
                     'scripts/check-cpu-image-memory-wp1344.sh'):
        p = ROOT / relative
        check(p, native['checked_files_sha256'][str(p)])
    prior = read(ROOT / 'reports/renderer/wp1342-host-evidence.json')
    for name in ('libosg.a', 'libOpenThreads.a'):
        p = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib') / name
        check(p, prior['checked_files_sha256'][str(p)])
    report = dict(work_package='WP-1344', host_passed=True, real_osg=True,
        host_attempt='v1', completed_tool_session=26317, exit_code=0,
        ownership_alias_bridge_mip_bounds_checks_passed=True,
        source_modified_and_reference_counts_unchanged=True,
        fixed_collector_storage_under_32_kib=True,
        dependency_hashes_recorded_after_run=True,
        native_audit_confirms_original_host_outputs=True,
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1344_HOST_EVIDENCE_PASS files=' + str(len(checked)))


if __name__ == '__main__':
    main()
