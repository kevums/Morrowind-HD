#!/usr/bin/env python3
"""Audit the global overlay consumer while preserving the UI-capacity baseline."""
import argparse
import json
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_global_map_publication_wp1360 import BASELINE, BASELINE_SHA
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, isolated_compile
from prepare_global_map_publication_wp1360 import transform
from prepare_ui_capacity_wp1359 import HEADERS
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
    def read(path, expected=None): return json.loads(check(path, expected).read_bytes())
    baseline = read(BASELINE, BASELINE_SHA)
    native = read(args.native)
    assert native['work_package'] == 'WP-1360' and native['diagnostic_only']
    assert native['baseline_sha256'] == BASELINE_SHA
    assert all(native[k] for k in ('link_passed', 'inputs_unchanged', 'source_restored', 'original_consumer_reproduced'))
    assert not native['changed_inputs'] and not native['production_baseline_promoted']
    assert not native['hardware_package_promoted'] and not native['local_map_pixels_produced']
    assert native['rebuilt_game_objects'] == 1 and native['retained_game_objects'] == 33
    assert native['protected_original_sha256'] == baseline['protected_original_sha256']
    assert len(native['protected_original_sha256']) == 45
    for p,h in native['watched_input_sha256'].items(): check(p,h)
    for p,h in native['protected_original_sha256'].items(): check(p,h)
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    original = check(manifest['original_source'], manifest['original_sha256'])
    candidate = check(manifest['candidate_source'], manifest['candidate_sha256'])
    header = check(manifest['publication_header'], manifest['publication_header_sha256'])
    assert transform(original.read_text()) == candidate.read_text()
    host = read(manifest['host_result'], manifest['host_result_sha256'])
    assert host['host_tests_passed'] and host['actual_ui_bridge_compiled']
    for p,h in host['checked_files_sha256'].items(): check(p,h)
    assert native['retained_ui_header_manifest'] == baseline['source_manifest']
    assert native['retained_ui_header_manifest_sha256'] == baseline['source_manifest_sha256']
    ui = read(native['retained_ui_header_manifest'], native['retained_ui_header_manifest_sha256'])
    assert set(ui['files']) == set(HEADERS)
    for name,row in ui['files'].items():
        check(ROOT / name, row['original_sha256'])
        check(Path(native['retained_ui_header_manifest']).parent / 'candidate' / name, row['candidate_sha256'])
    old = {u['target']:u for u in baseline['units']}
    current = {u['target']:u for u in native['units']}
    assert len(old) == len(current) == 34 and set(old) == set(current)
    selected = [t for t in old if Path(t).name == 'globalmap.cpp.obj']
    assert len(selected) == 1
    target = selected[0]
    assert {t for t in current if current[t] != old[t]} == {target}
    command_source = str(Path(old[target]['compile_command'][old[target]['compile_command'].index('-c') + 1]).resolve())
    assert set(native['engine_applied_copies']) == set(baseline['engine_applied_copies'])
    assert {p for p in native['engine_applied_copies']
        if native['engine_applied_copies'][p] != baseline['engine_applied_copies'][p]} == {command_source}
    assert native['engine_applied_copies'][command_source] == dict(path=str(candidate), sha256=digest(candidate))
    source = read(native['source_identity'], native['source_identity_sha256'])
    applied = {str(Path(source['source_root']) / name): dict(path=row['production'], sha256=row['production_sha256'])
        for name,row in source['files'].items()}
    applied.update(native['engine_applied_copies'])
    assert set(native['objects']) == {'control', 'candidate'}
    for variant,row in native['objects'].items():
        obj = check(row['object'], row['sha256'])
        check(str(obj) + '.d', row['dependency_file_sha256'])
        expected = set(old[target]['dependency_paths']) | ({str(header)} if variant == 'candidate' else set())
        assert compiled_dependencies(obj) == set(row['dependency_sha256']) == expected
        assert isolated_compile(old[target]['compile_command'], obj) == row['compile_command']
        for p,h in row['dependency_sha256'].items():
            actual = original if variant == 'control' and p == command_source else applied.get(p, {}).get('path', p)
            check(actual,h)
        if variant == 'control': assert row['sha256'] == old[target]['candidate_sha256']
        else:
            assert row['sha256'] == current[target]['candidate_sha256']
            before = native['objects']['control']['dependency_sha256']
            assert {p for p in before if before[p] != row['dependency_sha256'][p]} == {command_source}
    for unit in current.values():
        obj = check(unit['candidate_object'], unit['candidate_sha256'])
        check(str(obj) + '.d', unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_paths'])
    command = list(baseline['link_command'])
    assert len(native['archives']) == len(baseline['archives']) == 3
    for previous,new in zip(baseline['archives'], native['archives']):
        assert previous['original'] == new['original'] and new['ordered_members_verified']
        unchanged = new['original'] != old[target]['archive']
        assert new['baseline_reproduced_exactly'] == unchanged
        if unchanged: assert new['sha256'] == previous['sha256']
        replace_link_input(command, Path(previous['path']), Path(new['path']))
    directory = args.native.resolve().parent
    raw = check(directory / 'openmw-wp1360-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o') + 1] = str(raw)
    assert command == native['link_command']
    check(directory / 'SHA256SUMS')
    for line in (directory / 'SHA256SUMS').read_text().splitlines():
        h,p = line.split('  ', 1); check(p,h)
    final = check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports = [json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(directory / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    check(__file__)
    result = dict(work_package='WP-1360', verification_passed=True, diagnostic_only=True,
        native_evidence=str(args.native.resolve()), native_identity_sha256=digest(args.native),
        files_rehashed=len(checked), rebuilt_game_objects=1, retained_game_objects=33,
        protected_originals_unchanged=45, control_objects_reproduced=1,
        retained_ui_geometry_slots=640, world_geometry_slots=448,
        import_count=imports[0]['import_count_total'], eboot_sha256=digest(directory / 'EBOOT.BIN'),
        map_rendering_accepted=False, local_map_pixels_produced=False,
        production_baseline_promoted=False, hardware_package_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print('WP1360_NATIVE_AUDIT_PASS files=%d controls=1 rebuilt=1 retained=33' % len(checked))


if __name__ == '__main__':
    main()
