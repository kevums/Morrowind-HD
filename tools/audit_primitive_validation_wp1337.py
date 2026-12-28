#!/usr/bin/env python3
"""Audit the two validation-cache consumers, retained game objects and protected inputs."""
import argparse
import json
from pathlib import Path

from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest

ROOT = Path(__file__).resolve().parents[1]
BASELINE_SHA = '65eaae0ca911b70eea11ef7511363d6f1eeaeeae13cc0229c34b3dd65b4000fb'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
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
    correction = read(args.native.parent / 'metadata-label-correction.json')
    original = read(args.native.parent / 'candidate-identity-as-built.json', correction['as_built_identity_sha256'])
    check(args.native, correction['corrected_identity_sha256'])
    check(args.native.parent / 'builder-as-built.py', correction['as_built_builder_sha256'])
    check(ROOT / 'tools/build_primitive_validation_wp1337.py', correction['corrected_builder_sha256'])
    assert original['work_package'] == correction['before'] == 'WP-1336'
    assert correction['field'] == 'work_package' and correction['after'] == 'WP-1337'
    original['work_package'] = correction['after']
    assert original == native and not correction['binary_rebuilt']
    assert native['work_package'] == 'WP-1337' and len(native['units']) == 32
    assert len(native['compiled_targets']) == 2 and native['reused_baseline_units'] == 30
    assert all(native[k] for k in ('all_consumers_compiled', 'link_passed', 'inputs_unchanged', 'source_restored'))
    assert not native['changed_inputs'] and native['engine_source_overlays_applied']
    baseline = read(native['baseline'], BASELINE_SHA)
    assert native['baseline_sha256'] == BASELINE_SHA
    source = read(native['source_identity'], native['source_identity_sha256'])
    for p, h in source['input_sha256'].items(): check(p, h)
    assert len(native['protected_original_sha256']) == 40
    for p, h in native['protected_original_sha256'].items(): check(p, h)
    applied = {str(Path(source['source_root']) / n): dict(path=r['production'], sha256=r['production_sha256'])
        for n, r in source['files'].items()}
    applied.update(native['engine_applied_copies'])
    for p, h in native['expected_source_and_dependency_sha256'].items():
        if p in applied:
            assert applied[p]['sha256'] == h
            check(applied[p]['path'], h)
        else: check(p, h)
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    expected_sources = {'platform/ps3/osg/OsgPrimitiveValidationCache.hpp',
        'platform/ps3/osg/OsgRenderLeafBridge.cpp', 'platform/ps3/osg/OsgNativeWorldBridge.cpp'}
    assert set(manifest['source_sha256']) == expected_sources
    for p, h in manifest['source_sha256'].items():
        check(ROOT / p, h)
        check(ROOT / manifest['candidate_snapshot_root'] / p, h)
    for p, h in manifest['before_source_sha256'].items():
        check(ROOT / manifest['before_snapshot_root'] / p, h)
        assert baseline['expected_source_and_dependency_sha256'][str(ROOT / p)] == h
    assert {Path(t).name for t in native['compiled_targets']} == {
        'OsgRenderLeafBridge.cpp.obj', 'OsgNativeWorldBridge.cpp.obj'}
    new_header = str(ROOT / 'platform/ps3/osg/OsgPrimitiveValidationCache.hpp')
    assert set(native['added_dependencies']) == set(native['compiled_targets'])
    assert all(new_header in paths for paths in native['added_dependencies'].values())
    for name in ('RenderWorkTiming.hpp', 'EngineFrameTiming.hpp'):
        path = str(ROOT / 'platform/ps3/renderer' / name)
        assert native['expected_source_and_dependency_sha256'][path] == baseline['expected_source_and_dependency_sha256'][path]
    backend_header = str(ROOT / 'platform/ps3/rsx/RsxNativeWorldBackend.hpp')
    assert native['expected_source_and_dependency_sha256'][backend_header] == baseline['expected_source_and_dependency_sha256'][backend_header]
    previous = {u['target']: u for u in baseline['units']}
    for u in native['units']:
        obj = Path(u['candidate_object'])
        check(obj, u['candidate_sha256'])
        check(str(obj) + '.d', u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(u['dependency_paths'])
        if u['archive'] is None:
            assert native['link_command'].count(str(obj)) == 1
        if u['target'] not in native['compiled_targets']:
            assert u['candidate_sha256'] == previous[u['target']]['candidate_sha256']
    assert len(native['archives']) == 3 and all(a['ordered_member_payloads_verified'] for a in native['archives'])
    assert sum(a['unchanged_archive_reproduced_exactly'] for a in native['archives']) == 2
    check(args.native.parent / 'openmw-wp1337-v1-raw.elf', native['raw_sha256'])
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
    report = dict(work_package='WP-1337', verification_passed=True, files_rehashed=len(checked),
        rebuilt_native_consumers=2, reused_native_objects=30, linked_game_candidate=True,
        protected_originals_unchanged=40, engine_source_overlays_applied=True,
        zero_inline_savres_branches=True, valid_imports=585,
        native_evidence=str(args.native.resolve()), resource_cache_policy_changed=False, primitive_validation_reuse=True,
        inherited_metadata_label_corrected=True, original_metadata_and_builder_retained=True,
        game_runtime_acceptance=False, physical_ps3_evidence=False, hardware_package_promoted=False,
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1337_NATIVE_AUDIT_PASS files=' + str(len(checked)) + ' rebuilt=2 retained=30')


if __name__ == '__main__':
    main()
