#!/usr/bin/env python3
"""Recheck every controlled UI-capacity consumer and the finalized executable."""
import argparse
import json
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_ui_capacity_wp1359 import BASELINE, BASELINE_SHA
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, isolated_compile
from prepare_ui_capacity_wp1359 import HEADERS, transform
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
    assert native['work_package'] == 'WP-1359' and native['diagnostic_only']
    assert native['baseline_sha256'] == BASELINE_SHA
    assert all(native[k] for k in ('link_passed', 'inputs_unchanged', 'source_restored', 'original_consumers_reproduced'))
    assert not native['changed_inputs'] and not native['production_baseline_promoted']
    assert native['rebuilt_game_objects'] == 6 and native['retained_game_objects'] == 28
    assert native['protected_original_sha256'] == baseline['protected_original_sha256']
    assert native['engine_applied_copies'] == baseline['engine_applied_copies']
    for p,h in native['watched_input_sha256'].items(): check(p,h)
    for p,h in native['protected_original_sha256'].items(): check(p,h)
    source = read(native['source_identity'], native['source_identity_sha256'])
    applied = {str(Path(source['source_root']) / name): dict(path=row['production'], sha256=row['production_sha256'])
        for name,row in source['files'].items()}
    applied.update(native['engine_applied_copies'])
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    assert set(manifest['files']) == set(HEADERS)
    candidates = {}
    for name,row in manifest['files'].items():
        original = check(ROOT / name, row['original_sha256'])
        candidate = check(Path(native['source_manifest']).parent / 'candidate' / name, row['candidate_sha256'])
        assert transform(name, original.read_text()) == candidate.read_text()
        candidates[str(original)] = candidate
    host = read(native['host_result'], native['host_result_sha256'])
    assert host['control_churn_reproduced'] and host['deferred_handles_retained']
    assert host['warm_535_array_uploads'] == 0 and host['warm_535_array_hits'] == 535
    old = {u['target']:u for u in baseline['units']}
    current = {u['target']:u for u in native['units']}
    assert len(old) == len(current) == 34 and set(old) == set(current)
    selected = {t for t,u in old.items() if set(candidates).intersection(u['dependency_paths'])}
    assert len(selected) == 6 and set(native['objects']) == selected
    assert {t for t in current if current[t] != old[t]} == selected
    for target, variants in native['objects'].items():
        assert set(variants) == {'control', 'candidate'}
        for variant,row in variants.items():
            obj = check(row['object'], row['sha256'])
            check(str(obj) + '.d', row['dependency_file_sha256'])
            assert compiled_dependencies(obj) == set(row['dependency_sha256']) == set(old[target]['dependency_paths'])
            assert isolated_compile(old[target]['compile_command'], obj) == row['compile_command']
            for p,h in row['dependency_sha256'].items():
                actual = candidates[p] if variant == 'candidate' and p in candidates else applied.get(p, {}).get('path', p)
                check(actual, h)
            if variant == 'control':
                assert row['sha256'] == old[target]['candidate_sha256']
            else:
                assert row['sha256'] == current[target]['candidate_sha256']
                before = variants['control']['dependency_sha256']
                assert {p for p in before if before[p] != row['dependency_sha256'][p]} == set(candidates).intersection(before)
    for unit in current.values():
        check(unit['candidate_object'], unit['candidate_sha256'])
        check(unit['candidate_object'] + '.d', unit['generated_dependencies_sha256'])
    command = list(baseline['link_command'])
    for target in selected:
        if old[target]['archive'] is None:
            replace_link_input(command, Path(old[target]['candidate_object']), Path(current[target]['candidate_object']))
    changed_archives = {old[t]['archive'] for t in selected if old[t]['archive'] is not None}
    assert len(native['archives']) == len(baseline['archives']) == 3
    for previous, new in zip(baseline['archives'], native['archives']):
        assert previous['original'] == new['original'] and new['ordered_members_verified']
        unchanged = new['original'] not in changed_archives
        assert new['baseline_reproduced_exactly'] == unchanged
        if unchanged: assert new['sha256'] == previous['sha256']
        replace_link_input(command, Path(previous['path']), Path(new['path']))
    directory = args.native.resolve().parent
    raw = check(directory / 'openmw-wp1359-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o') + 1] = str(raw)
    assert command == native['link_command']
    check(directory / 'SHA256SUMS')
    for line in (directory / 'SHA256SUMS').read_text().splitlines():
        h,p = line.split('  ', 1); check(p,h)
    final = check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports = [json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed']
    restored = read(directory / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    check(__file__)
    result = dict(work_package='WP-1359', verification_passed=True, diagnostic_only=True,
        native_evidence=str(args.native.resolve()), native_identity_sha256=digest(args.native),
        files_rehashed=len(checked), rebuilt_game_objects=6, retained_game_objects=28,
        protected_originals_unchanged=45, headers_restored=True, control_objects_reproduced=6,
        import_count=imports[0]['import_count_total'], eboot_sha256=digest(directory / 'EBOOT.BIN'),
        ui_geometry_slots=640, world_geometry_slots=448, stereo_ui_packets=1024,
        menu_performance_fixed=False, stereo_runtime_accepted=False, map_rendering_accepted=False,
        production_baseline_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print('WP1359_NATIVE_AUDIT_PASS files=%d controls=6 rebuilt=6 retained=28' % len(checked))


if __name__ == '__main__':
    main()
