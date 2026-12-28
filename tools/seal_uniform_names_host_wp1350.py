#!/usr/bin/env python3
"""Freeze the successful actual-OSG uniform-name regression closure."""
import argparse
import json
from pathlib import Path
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-root', type=Path, required=True)
    parser.add_argument('--log', type=Path, required=True)
    parser.add_argument('--prior-log', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    log = args.log.read_text()
    assert 'WP1350_HOST_REGRESSIONS_PASS' in log
    assert 'WP1339_HOST_REGRESSIONS_PASS' in args.prior_log.read_text()
    marker = next(line for line in log.splitlines() if line.startswith('WP1350_PREPARED_NAMES_PASS'))
    assert 'names=18' in marker and 'warm_allocations=0' in marker
    checked = {str(p.resolve()): digest(p) for p in args.host_root.iterdir() if p.is_file()}
    for p in args.host_root.glob('*.o'):
        for dep in compiled_dependencies(p): checked[dep] = digest(Path(dep))
    for name in ('check-uniform-names-wp1350', 'check-uniform-query-wp1339',
                 'check-leaf-phases-wp1338', 'check-primitive-validation-wp1337',
                 'check-first-person-extraction-wp1329', 'check-untextured-pipeline-wp1322'):
        p = ROOT / 'scripts' / (name + '.sh'); checked[str(p)] = digest(p)
    for name in ('tools/seal_uniform_names_host_wp1350.py', 'tools/prepare_uniform_names_wp1350.py',
                 'tools/generate_untextured_shader_fixture_wp1321.py', 'tools/generate_particle_shader_fixture_wp1319.py',
                 'reports/renderer/wp1321-untextured-shader-source.json',
                 'reports/renderer/wp1318-particle-shader-source-comparison.json',
                 'reports/renderer/wp1339-uniform-query-source-v1.json'):
        p = ROOT / name; checked[str(p)] = digest(p)
    for name in ('libosgUtil.a', 'libosg.a', 'libOpenThreads.a'):
        p = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib') / name
        checked[str(p)] = digest(p)
    checked[str(args.log.resolve())] = digest(args.log)
    checked[str(args.prior_log.resolve())] = digest(args.prior_log)
    report = dict(work_package='WP-1350', host_regressions_passed=True, marker=marker,
        allocation_measurement='Actual production query names and resolver against real host OSG; not a PS3 allocator measurement.',
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1350_HOST_SEAL_PASS files=' + str(len(checked)))


if __name__ == '__main__': main()
