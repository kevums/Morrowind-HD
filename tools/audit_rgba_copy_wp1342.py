#!/usr/bin/env python3
"""Verify the controlled global-map replacement, retained game and restored originals."""
import argparse
import json
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_large_alloc_trace_wp1341 import BASELINE, BASELINE_SHA
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile
from prepare_rgba_copy_wp1342 import SOURCE, NAME, TARGET, SOURCE_SHA, OBJECT_SHA, HEADER, INCLUDES, REPLACEMENT
from relink_scene_heap_census_wp1313 import rule
from verify_restoration_manifest_wp1316 import digest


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
        return p
    def read(path, expected=None): return json.loads(check(path, expected).read_bytes())
    native = read(args.native)
    baseline = read(BASELINE, BASELINE_SHA)
    assert native['work_package'] == 'WP-1342' and native['baseline_sha256'] == BASELINE_SHA
    assert all(native[k] for k in ('original_global_map_reproduced', 'all_consumers_compiled',
        'link_passed', 'inputs_unchanged', 'source_restored', 'engine_source_overlays_applied'))
    assert native['compiled_targets'] == [TARGET] and native['reused_baseline_units'] == 32
    assert not native['changed_inputs'] and not native['allocation_wrappers_linked']
    assert len(native['units']) == 33 and len(native['protected_original_sha256']) == 42
    for p, h in native['watched_input_sha256'].items(): check(p, h)
    for p, h in native['protected_original_sha256'].items(): check(p, h)
    check(SOURCE / NAME, SOURCE_SHA)
    check(ENGINE / TARGET, OBJECT_SHA)
    control = check(native['control_object'], OBJECT_SHA)
    check(str(control) + '.d', native['control_dependencies_sha256'])
    assert compiled_dependencies(control) == set(native['control_dependency_sha256'])
    assert isolated_compile(rule(ENGINE, TARGET), control) == native['control_compile_command']
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    before = check(Path(manifest['before_snapshot_root']) / NAME, SOURCE_SHA).read_text()
    candidate = check(Path(manifest['candidate_snapshot_root']) / NAME, manifest['engine_candidate_sha256']).read_text()
    call = '            mOverlayImage->copySubImage(imageDest.mX, imageDest.mY, 0, imageDest.mImage);'
    assert candidate == before.replace('#include <osg/Texture2D>\n', '#include <osg/Texture2D>\n' + INCLUDES, 1).replace(call, REPLACEMENT, 1)
    check(ROOT / HEADER, manifest['source_sha256'][HEADER])
    check(Path(manifest['candidate_snapshot_root']) / HEADER, manifest['source_sha256'][HEADER])
    source = read(native['source_identity'], native['source_identity_sha256'])
    applied = {str(SOURCE / n): dict(path=r['production'], sha256=r['production_sha256']) for n, r in source['files'].items()}
    applied.update(native['engine_applied_copies'])
    for p, h in native['expected_source_and_dependency_sha256'].items():
        if p in applied:
            assert applied[p]['sha256'] == h
            check(applied[p]['path'], h)
        else: check(p, h)
    old_units = {u['target']: u for u in baseline['units']}
    for u in native['units']:
        obj = check(u['candidate_object'], u['candidate_sha256'])
        check(str(obj) + '.d', u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(u['dependency_paths'])
        assert isolated_compile(rule(Path(u['build']), u['target']), obj) == u['compile_command']
        if u['target'] != TARGET: assert u == old_units[u['target']]
    command = list(baseline['link_command'])
    assert len(native['archives']) == 3
    assert sum(a['unchanged_archive_reproduced_exactly'] for a in native['archives']) == 2
    for old, new in zip(baseline['archives'], native['archives']):
        assert old['original'] == new['original'] and new['ordered_member_payloads_verified']
        if new['unchanged_archive_reproduced_exactly']: assert old['sha256'] == new['sha256']
        else: assert 'globalmap.cpp.obj' in new['replaced_members']
        replace_link_input(command, Path(old['path']), Path(new['path']))
    raw = check(args.native.resolve().parent / 'openmw-wp1342-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o') + 1] = str(raw)
    assert command == native['link_command'] and not any('--wrap' in x for x in command)
    check(args.native.parent / 'SHA256SUMS')
    for line in (args.native.parent / 'SHA256SUMS').read_text().splitlines():
        h, p = line.split('  ', 1)
        check(p, h)
    final_text = check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final_text and 'branches=0' in final_text
    imports = [json.loads(line) for line in final_text.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(args.native.parent / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    report = dict(work_package='WP-1342', verification_passed=True, files_rehashed=len(checked),
        rebuilt_native_consumers=1, reused_native_objects=32, original_global_map_reproduced_exactly=True,
        protected_originals_unchanged=42, valid_imports=585, zero_inline_savres_branches=True,
        allocation_wrappers_linked=False, only_global_map_copy_changed=True,
        game_runtime_acceptance=False, physical_ps3_evidence=False, hardware_package_promoted=False,
        native_evidence=str(args.native.resolve()), checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1342_NATIVE_AUDIT_PASS files=' + str(len(checked)) + ' rebuilt=1 retained=32 originals=42')


if __name__ == '__main__':
    main()
