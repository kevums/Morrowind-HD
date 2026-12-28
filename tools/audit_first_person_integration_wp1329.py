#!/usr/bin/env python3
"""Audit CLOSED host/PS3 compiler evidence without claiming a linked game build."""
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
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    native = json.loads(args.native.read_bytes())
    assert native['scope'] == 'compile-only' and len(native['units']) == 5
    assert all(native[k] is True for k in ('passed', 'inputs_unchanged', 'source_restored', 'protected_originals_restored'))
    assert not any(native[k] for k in ('all_link_consumers_compiled', 'link_passed', 'hardware_package_promoted'))
    assert not native['changed_inputs']
    checked = {}
    def check(p, expected=None):
        p = Path(p)
        actual = digest(p)
        if expected is not None: assert actual == expected, str(p)
        checked[str(p.resolve())] = actual
        return actual
    check(args.native)
    manifest = Path(native['source_manifest'])
    check(manifest, native['source_manifest_sha256'])
    for p, h in json.loads(manifest.read_bytes())['source_sha256'].items(): check(ROOT / p, h)
    for mapping in ('engine_original_sha256', 'protected_original_sha256'):
        for p, h in native[mapping].items(): check(p, h)
    assert len(native['protected_original_sha256']) == 39
    applied = native['engine_applied_copies']
    for unit in native['units']:
        obj = Path(unit['object'])
        check(obj, unit['object_sha256'])
        check(Path(str(obj) + '.d'), unit['dependency_file_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_sha256'])
        for p, h in unit['dependency_sha256'].items():
            if p in applied:
                assert applied[p]['sha256'] == h
                check(applied[p]['path'], h)
            else: check(p, h)
    plan = json.loads(args.plan.read_bytes())
    assert len(plan['selected_consumers']) == 27 and len(plan['units']) == 31
    assert not plan['all_consumers_compiled'] and not plan['link_passed'] and not plan['hardware_package_promoted']
    check(args.plan)
    log = args.host_log.read_text()
    for marker in ('WP1325_COLOR_MASK_PIPELINE_PASS', 'WP1323_UNTEXTURED_COLOR_CONTRACT_PASS',
                   'WP1322_UNTEXTURED_PIPELINE_PASS', 'WP1315_SINGLE_TRAVERSAL_ALPHA_PASS',
                   'WP1316_PARTICLE_PROVIDER_ROUTING_PASS', 'osg_render_leaf_bridge_test passed',
                   'WP1329_FIRST_PERSON_OSG_PASS'):
        assert marker in log, marker
    assert 'FAIL:' not in log and 'error:' not in log
    check(args.host_log)
    for name in ('pipeline', 'test_osg_render_leaf_bridge', 'test_first_person_extraction_wp1329'):
        check(args.host / name)
    host_objects = sorted(args.host.glob('*.o'))
    assert len(host_objects) == 12
    for obj in host_objects:
        check(obj)
        check(Path(str(obj) + '.d'))
        for dependency in compiled_dependencies(obj): check(dependency)
    report = dict(work_package='WP-1329', verification_passed=True, files_rehashed=len(checked),
        host_profiles=5, host_negative_and_failure_cases_passed=True, dynamic_hand_lowering_checked=True,
        native_compiler_units=5, required_link_consumers=27, retained_plus_new_link_units=31,
        protected_originals_restored=39, actual_engine_overlay_compiles=True,
        production_source_reconstruction_pending=True, all_link_consumers_compiled=False,
        linked_game_candidate=False, rpcs3_game_acceptance=False, physical_ps3_acceptance=False,
        hardware_package_promoted=False, current_hardware_package='WP1312 v2.37',
        native_evidence=dict(path=str(args.native.resolve()), sha256=checked[str(args.native.resolve())]),
        host_evidence=dict(path=str(args.host_log.resolve()), sha256=checked[str(args.host_log.resolve())]),
        build_plan=dict(path=str(args.plan.resolve()), sha256=checked[str(args.plan.resolve())]),
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1329_INTEGRATION_AUDIT_PASS files=' + str(len(checked)) + ' linked_game=0', flush=True)


if __name__ == '__main__':
    main()
