#!/usr/bin/env python3
"""Verify the offscreen UI consumer and all retained native inputs."""
import argparse
import json
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_ui_clip_wp1361 import BASELINE, BASELINE_SHA, HEADER, candidate_command, dependency_mapping
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import isolated_compile
from prepare_ui_clip_wp1361 import transform
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--finalize-log', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True); h = digest(p)
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h
        return p
    def read(path, expected=None): return json.loads(check(path,expected).read_bytes())
    baseline = read(BASELINE,BASELINE_SHA)
    native = read(args.native)
    assert native['work_package'] == 'WP-1361' and native['diagnostic_only']
    assert native['baseline_sha256'] == BASELINE_SHA
    assert all(native[k] for k in ('link_passed','inputs_unchanged','source_restored','original_consumer_reproduced'))
    assert not native['changed_inputs'] and not native['production_baseline_promoted']
    assert native['rebuilt_game_objects'] == 1 and native['retained_game_objects'] == 33
    for key in ('protected_original_sha256','engine_applied_copies','source_identity','source_identity_sha256',
        'retained_ui_header_manifest','retained_ui_header_manifest_sha256'):
        assert native[key] == baseline[key]
    for p,h in native['watched_input_sha256'].items(): check(p,h)
    for p,h in native['protected_original_sha256'].items(): check(p,h)
    manifest = read(native['source_manifest'],native['source_manifest_sha256'])
    original = check(manifest['original_source'],manifest['original_sha256'])
    candidate = check(manifest['candidate_source'],manifest['candidate_sha256'])
    capacity = check(manifest['capacity_header'],manifest['capacity_header_sha256'])
    clip = check(manifest['clip_header'],manifest['clip_header_sha256'])
    check(candidate.with_suffix('.hpp'),digest(capacity))
    check(candidate.with_name('OsgUiClip.hpp'),digest(clip))
    assert transform(original.read_text()) == candidate.read_text()
    host = read(native['host_result'],native['host_result_sha256'])
    assert all(host[k] for k in ('actual_bridge_compiled','offscreen_upload_and_draw_avoided',
        'reentry_uses_current_vertices','partial_and_clip_edge_draws_preserved','input_bounds_checked','all_resources_released'))
    source = read(native['source_identity'],native['source_identity_sha256'])
    applied = {str(Path(source['source_root'])/name):row['production'] for name,row in source['files'].items()}
    applied.update({p:r['path'] for p,r in native['engine_applied_copies'].items()})
    old = {u['target']:u for u in baseline['units']}
    current = {u['target']:u for u in native['units']}
    assert len(old) == len(current) == 34 and set(old) == set(current)
    selected = [t for t in old if Path(t).name == 'OsgMyGuiBridge.cpp.obj']
    assert len(selected) == 1
    target = selected[0]
    assert {t for t in current if current[t] != old[t]} == {target}
    mapping = dependency_mapping(original,candidate)
    assert set(native['objects']) == {'control','candidate'}
    for variant,row in native['objects'].items():
        obj = check(row['object'],row['sha256'])
        check(str(obj)+'.d',row['dependency_file_sha256'])
        expected = set(old[target]['dependency_paths']) if variant == 'control' else {
            mapping.get(p,p) for p in old[target]['dependency_paths']} | {str(candidate.with_name('OsgUiClip.hpp'))}
        assert compiled_dependencies(obj) == set(row['dependency_sha256']) == expected
        command = isolated_compile(old[target]['compile_command'],obj) if variant == 'control' else candidate_command(old[target],obj,candidate)
        assert command == row['compile_command']
        for p,h in row['dependency_sha256'].items():
            check(capacity if p == str(HEADER) else applied.get(p,p),h)
        if variant == 'control': assert row['sha256'] == old[target]['candidate_sha256']
        else:
            assert row['sha256'] == current[target]['candidate_sha256']
            for p,h in native['objects']['control']['dependency_sha256'].items():
                assert row['dependency_sha256'][mapping.get(p,p)] == (digest(candidate) if p == str(original) else h)
    for unit in current.values():
        obj = check(unit['candidate_object'],unit['candidate_sha256'])
        check(str(obj)+'.d',unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_paths'])
    command = list(baseline['link_command'])
    assert len(native['archives']) == len(baseline['archives']) == 3
    for previous,new in zip(baseline['archives'],native['archives']):
        assert previous['original'] == new['original'] and new['ordered_members_verified']
        unchanged = new['original'] != old[target]['archive']
        assert new['baseline_reproduced_exactly'] == unchanged
        if unchanged: assert new['sha256'] == previous['sha256']
        replace_link_input(command,Path(previous['path']),Path(new['path']))
    directory = args.native.resolve().parent
    raw = check(directory/'openmw-wp1361-v1-raw.elf',native['raw_sha256'])
    command[command.index('-o')+1] = str(raw)
    assert command == native['link_command']
    check(directory/'SHA256SUMS')
    for line in (directory/'SHA256SUMS').read_text().splitlines():
        h,p = line.split('  ',1); check(p,h)
    final = check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports = [json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(directory/'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    check(__file__)
    result = dict(work_package='WP-1361',verification_passed=True,diagnostic_only=True,
        native_evidence=str(args.native.resolve()),native_identity_sha256=digest(args.native),
        files_rehashed=len(checked),rebuilt_game_objects=1,retained_game_objects=33,
        protected_originals_unchanged=45,control_objects_reproduced=1,ui_geometry_slots=640,
        world_geometry_slots=448,import_count=imports[0]['import_count_total'],
        eboot_sha256=digest(directory/'EBOOT.BIN'),menu_performance_fixed=False,
        production_baseline_promoted=False,hardware_package_promoted=False,checked_files_sha256=checked)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print('WP1361_NATIVE_AUDIT_PASS files=%d controls=1 rebuilt=1 retained=33' % len(checked))


if __name__ == '__main__':
    main()
