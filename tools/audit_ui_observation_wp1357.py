#!/usr/bin/env python3
"""Audit the diagnostic UI executable; do not accept menu or map behavior."""
import argparse
import json
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_ui_observation_wp1357 import BASELINE, BASELINE_SHA
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile
from prepare_ui_observation_wp1357 import NAME, SOURCE_SHA, transform
from relink_scene_heap_census_wp1313 import rule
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
    assert native['work_package'] == 'WP-1357' and native['diagnostic_only']
    assert native['baseline_sha256'] == BASELINE_SHA and native['link_passed'] and native['inputs_unchanged']
    assert not native['changed_inputs'] and not native['production_baseline_promoted']
    assert native['rebuilt_game_objects'] == 1 and native['retained_game_objects'] == 33
    assert len(native['units']) == 34 and native['protected_original_sha256'] == baseline['protected_original_sha256']
    assert native['engine_applied_copies'] == baseline['engine_applied_copies']
    for p, h in native['watched_input_sha256'].items(): check(p, h)
    for p, h in native['protected_original_sha256'].items(): check(p, h)
    source = read(native['source_manifest'], native['source_manifest_sha256'])
    original = check(ROOT / NAME, SOURCE_SHA)
    candidate = check(source['candidate_source'], source['candidate_sha256'])
    observer = check(source['observer_header'], source['observer_sha256'])
    assert transform(original.read_text()) == candidate.read_text()
    check(ROOT / 'platform/ps3/osg/OsgUiObservation.hpp', source['observer_sha256'])
    host = read(native['host_result'], native['host_result_sha256'])
    assert host['observer_does_not_change_draws'] and host['capacity_evictions_distinguished_from_modified_arrays']
    prior = {u['target']: u for u in baseline['units']}
    changed = [u for u in native['units'] if u != prior[u['target']]]
    assert len(changed) == 1 and Path(changed[0]['candidate_object']).name == 'OsgMyGuiBridge.cpp.obj'
    unit = changed[0]
    for variant in ('control', 'candidate'):
        row = native['objects'][variant]
        obj = check(row['object'], row['sha256'])
        check(str(obj) + '.d', row['dependency_file_sha256'])
        assert compiled_dependencies(obj) == set(row['dependency_sha256'])
        for p, h in row['dependency_sha256'].items(): check(p, h)
        command = isolated_compile(rule(ENGINE, unit['target']), obj)
        if variant == 'control':
            assert row['sha256'] == prior[unit['target']]['candidate_sha256']
            assert set(row['dependency_sha256']) == set(prior[unit['target']]['dependency_paths'])
        else:
            indexes = [i for i, t in enumerate(command) if not t.startswith('-') and Path(t).name == 'OsgMyGuiBridge.cpp']
            assert len(indexes) == 1
            command[indexes[0]] = str(candidate)
            command.append('-I' + str(original.parent))
            assert str(observer) in row['dependency_sha256']
        assert command == row['compile_command']
    for unit in native['units']:
        check(unit['candidate_object'], unit['candidate_sha256'])
        check(unit['candidate_object'] + '.d', unit['generated_dependencies_sha256'])
    command = list(baseline['link_command'])
    assert len(native['archives']) == len(baseline['archives']) == 3
    for old, new in zip(baseline['archives'], native['archives']):
        assert old['original'] == new['original'] and new['ordered_members_verified']
        unchanged = new['original'] != changed[0]['archive']
        assert new['baseline_reproduced_exactly'] == unchanged
        if unchanged: assert new['sha256'] == old['sha256']
        replace_link_input(command, Path(old['path']), Path(new['path']))
    directory = args.native.resolve().parent
    raw = check(directory / 'openmw-wp1357-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o') + 1] = str(raw)
    assert command == native['link_command']
    check(directory / 'SHA256SUMS')
    for line in (directory / 'SHA256SUMS').read_text().splitlines():
        h, p = line.split('  ', 1); check(p, h)
    final = check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports = [json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed']
    restored = read(directory / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    check(__file__)
    report = dict(work_package='WP-1357', verification_passed=True, diagnostic_only=True,
        native_evidence=str(args.native.resolve()), native_identity_sha256=digest(args.native), files_rehashed=len(checked),
        rebuilt_game_objects=1, retained_game_objects=33, protected_originals_unchanged=45,
        import_count=imports[0]['import_count_total'], eboot_sha256=digest(directory / 'EBOOT.BIN'),
        actual_menu_cache_churn_observed=False, map_rendering_accepted=False,
        production_baseline_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print('WP1357_NATIVE_AUDIT_PASS files=%d rebuilt=1 retained=33' % len(checked))


if __name__ == '__main__': main()
