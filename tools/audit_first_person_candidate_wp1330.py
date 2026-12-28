#!/usr/bin/env python3
"""Verify the closed full-game build and retained production-source provenance."""
import argparse
import json
from pathlib import Path

from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--host', type=Path, required=True)
    parser.add_argument('--host-log', type=Path, required=True)
    parser.add_argument('--finalize-log', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True)
        h = digest(p)
        if expected is not None and h != expected: raise RuntimeError('Identity changed: ' + str(p))
        checked[str(p)] = h
        return h
    def read(path, expected=None):
        check(path, expected)
        return json.loads(Path(path).read_bytes())
    native = read(args.native)
    assert native['work_package'] == 'WP-1330'
    assert len(native['units']) == 31 and len(native['compiled_targets']) == 28 and native['reused_baseline_units'] == 3
    assert all(native[k] is True for k in ('all_consumers_compiled', 'link_passed', 'inputs_unchanged', 'source_restored'))
    assert not native['changed_inputs'] and not native['active_source_changed'] and not native['hardware_package_promoted']
    source = read(native['source_identity'], native['source_identity_sha256'])
    control = read(native['engine_control'], native['engine_control_sha256'])
    assert len(control['units']) == 15 and all(control[k] for k in ('passed', 'inputs_unchanged', 'source_restored'))
    assert control['source_identity_sha256'] == native['source_identity_sha256']
    assert len(source['protected_original_sha256']) == 39 and len(source['retained_build_source_matches']) == 6
    for p, h in source['input_sha256'].items(): check(p, h)
    production = {}
    for relative, row in source['files'].items():
        check(row['original'], row['original_sha256'])
        check(row['production'], row['production_sha256'])
        production[str(Path(source['source_root']) / relative)] = dict(path=row['production'], sha256=row['production_sha256'])
    assert len(production) == 27
    def check_dependencies(mapping, copies):
        for p, h in mapping.items():
            if p in copies:
                assert copies[p]['sha256'] == h
                check(copies[p]['path'], h)
            else: check(p, h)
    check_dependencies(control['expected_dependency_sha256'], production)
    for unit in control['units']:
        assert unit['reproduced_exactly'] and unit['control_sha256'] == unit['original_sha256']
        obj = Path(unit['control_object'])
        check(obj, unit['control_sha256'])
        check(str(obj) + '.d', unit['dependency_file_sha256'])
        check(unit['original_object'], unit['original_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_paths'])
    applied = {**production, **native['engine_applied_copies']}
    assert len(native['engine_applied_copies']) == 3
    check_dependencies(native['expected_source_and_dependency_sha256'], applied)
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    for p, h in manifest['source_sha256'].items(): check(ROOT / p, h)
    for unit in native['units']:
        obj = Path(unit['candidate_object'])
        check(obj, unit['candidate_sha256'])
        check(str(obj) + '.d', unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_paths'])
    assert len(native['archives']) == 3 and all(a['ordered_member_payloads_verified'] for a in native['archives'])
    check(args.native.parent / 'openmw-wp1330-v1-raw.elf', native['raw_sha256'])
    sums = args.native.parent / 'SHA256SUMS'
    check(sums)
    for line in sums.read_text().splitlines():
        h, p = line.split('  ', 1)
        check(p, h)
    restored = read(args.native.parent / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    for row in restored['files']: check(row['path'], row['expected_sha256'])
    check(args.finalize_log)
    final_text = args.finalize_log.read_text()
    assert 'PASS' in final_text and 'Traceback' not in final_text
    check(args.host_log)
    host_text = args.host_log.read_text()
    for marker in ('WP1325_COLOR_MASK_PIPELINE_PASS', 'WP1323_UNTEXTURED_COLOR_CONTRACT_PASS',
                   'WP1322_UNTEXTURED_PIPELINE_PASS', 'WP1315_SINGLE_TRAVERSAL_ALPHA_PASS',
                   'WP1316_PARTICLE_PROVIDER_ROUTING_PASS', 'osg_render_leaf_bridge_test passed',
                   'WP1329_FIRST_PERSON_OSG_PASS'):
        assert marker in host_text, marker
    assert 'FAIL:' not in host_text and 'error:' not in host_text
    for name in ('pipeline', 'test_osg_render_leaf_bridge', 'test_first_person_extraction_wp1329'):
        check(args.host / name)
    for obj in args.host.glob('*.o'):
        check(obj)
        check(str(obj) + '.d')
        for dep in compiled_dependencies(obj): check(dep)
    report = dict(work_package='WP-1330', verification_passed=True, files_rehashed=len(checked),
        exact_original_engine_controls=15, reconstructed_source_files=27, protected_originals_restored=39,
        rebuilt_native_consumers=28, retained_plus_new_link_units=31, linked_game_candidate=True,
        host_profiles=5, native_evidence=str(args.native.resolve()),
        game_runtime_acceptance=False, physical_ps3_acceptance=False, hardware_package_promoted=False,
        current_hardware_package='WP1312 v2.37', checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1330_NATIVE_AUDIT_PASS files=' + str(len(checked)) + ' linked_game=1', flush=True)


if __name__ == '__main__':
    main()
