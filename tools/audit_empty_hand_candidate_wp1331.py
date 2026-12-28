#!/usr/bin/env python3
"""Audit the incremental native build and the final fixture linked to unchanged host core objects."""
import argparse
import json
from pathlib import Path

from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest

ROOT = Path(__file__).resolve().parents[1]
BASELINE_SHA = '910e8ef85d5b86c1c689bfae02c7de700fc75434023e9da02dd9982d265d9104'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--core-host', type=Path, required=True)
    parser.add_argument('--core-log', type=Path, required=True)
    parser.add_argument('--fixture', type=Path, required=True)
    parser.add_argument('--fixture-result', type=Path, required=True)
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
    assert native['work_package'] == 'WP-1331' and len(native['units']) == 31
    assert len(native['compiled_targets']) == 1 and native['reused_baseline_units'] == 30
    assert all(native[k] for k in ('all_consumers_compiled', 'link_passed', 'inputs_unchanged', 'source_restored'))
    assert not native['changed_inputs'] and not native['engine_source_overlays_applied']
    baseline = read(native['baseline'], BASELINE_SHA)
    assert native['baseline_sha256'] == BASELINE_SHA
    source = read(native['source_identity'], native['source_identity_sha256'])
    for p, h in source['input_sha256'].items(): check(p, h)
    assert len(source['protected_original_sha256']) == 39
    for p, h in source['protected_original_sha256'].items(): check(p, h)
    applied = {str(Path(source['source_root']) / n): dict(path=r['production'], sha256=r['production_sha256'])
        for n, r in source['files'].items()}
    applied.update(native['engine_applied_copies'])
    for p, h in native['expected_source_and_dependency_sha256'].items():
        if p in applied:
            assert applied[p]['sha256'] == h
            check(applied[p]['path'], h)
        else: check(p, h)
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    assert set(manifest['source_sha256']) == {'platform/ps3/osg/OsgRenderLeafBridge.cpp'}
    for p, h in manifest['source_sha256'].items(): check(ROOT / p, h)
    previous = {u['target']: u for u in baseline['units']}
    for u in native['units']:
        obj = Path(u['candidate_object'])
        check(obj, u['candidate_sha256'])
        check(str(obj) + '.d', u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(u['dependency_paths'])
        if u['target'] not in native['compiled_targets']:
            assert u['candidate_sha256'] == previous[u['target']]['candidate_sha256']
    assert len(native['archives']) == 3 and all(a['ordered_member_payloads_verified'] for a in native['archives'])
    assert sum(a['unchanged_archive_reproduced_exactly'] for a in native['archives']) == 2
    check(args.native.parent / 'openmw-wp1331-v1-raw.elf', native['raw_sha256'])
    sums = args.native.parent / 'SHA256SUMS'
    check(sums)
    for line in sums.read_text().splitlines():
        h, p = line.split('  ', 1)
        check(p, h)
    check(args.finalize_log)
    final_text = args.finalize_log.read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final_text and 'branches=0' in final_text
    imports = [json.loads(line) for line in final_text.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(args.native.parent / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    check(args.core_log)
    core_text = args.core_log.read_text()
    for marker in ('WP1325_COLOR_MASK_PIPELINE_PASS', 'WP1323_UNTEXTURED_COLOR_CONTRACT_PASS',
                   'WP1322_UNTEXTURED_PIPELINE_PASS', 'WP1315_SINGLE_TRAVERSAL_ALPHA_PASS',
                   'WP1316_PARTICLE_PROVIDER_ROUTING_PASS', 'osg_render_leaf_bridge_test passed'):
        assert marker in core_text
    # The V3 log retains a real fixture-construction failure: bin -1 was used
    # as an ordinary child, but is reserved for sky routing. Only its passing,
    # unchanged core objects and regressions are reused by the corrected V5 test.
    assert 'FAIL: ordinary child bins with real hands still receive both passes' in core_text
    objects = [p for p in args.core_host.glob('*.o') if p.name != 'test_first_person_extraction_wp1329.o']
    assert len(objects) == 11
    objects.append(args.fixture / 'test.o')
    for obj in objects:
        check(obj)
        check(str(obj) + '.d')
        for dep in compiled_dependencies(obj): check(dep)
    for binary in (args.core_host / 'pipeline', args.core_host / 'test_osg_render_leaf_bridge', args.fixture / 'test'):
        check(binary)
    receipt = read(args.fixture_result)
    assert receipt['exit_code'] == 0 and 'WP1331_EMPTY_HANDS_PASS profiles=5' in receipt['output']
    assert 'WP1329_FIRST_PERSON_OSG_PASS profiles=5' in receipt['output'] and 'FAIL:' not in receipt['output']
    report = dict(work_package='WP-1331', verification_passed=True, files_rehashed=len(checked),
        rebuilt_native_consumers=1, reused_native_objects=30, linked_game_candidate=True,
        protected_originals_unchanged=39, engine_source_overlays_applied=False,
        final_fixture_profiles=5, empty_pass_elision_and_nonempty_passes_verified=True,
        historical_fixture_failure_retained=True, core_host=str(args.core_host.resolve()),
        final_fixture=str(args.fixture.resolve()), native_evidence=str(args.native.resolve()),
        game_runtime_acceptance=False, physical_ps3_evidence=False, hardware_package_promoted=False,
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1331_NATIVE_AUDIT_PASS files=' + str(len(checked)) + ' rebuilt=1 retained=30')


if __name__ == '__main__':
    main()
