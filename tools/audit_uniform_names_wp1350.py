#!/usr/bin/env python3
"""Verify prepared query names, exact control, retained units and finalized PPU imports."""
import argparse
import json
from pathlib import Path
from build_additive_fog_candidate_wp1319 import replace_link_input
from build_uniform_names_wp1350 import TARGET
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile
from prepare_uniform_names_wp1350 import BASELINE, BASELINE_SHA, NAME, BEFORE_SHA, transform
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
        p = Path(path).resolve(strict=True); h = digest(p)
        if expected is not None and h != expected: raise RuntimeError('Identity changed: ' + str(p))
        checked[str(p)] = h
        return p
    def read(path, expected=None): return json.loads(check(path, expected).read_bytes())
    native = read(args.native)
    baseline = read(BASELINE, BASELINE_SHA)
    assert native['work_package'] == 'WP-1350' and native['baseline_sha256'] == BASELINE_SHA
    assert not native['diagnostic_only'] and native['production_candidate'] and not native['production_baseline_promoted']
    assert all(native[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled', 'link_passed',
        'inputs_unchanged', 'source_restored', 'engine_source_overlays_applied'))
    assert not native['changed_inputs'] and not native['allocation_wrappers_linked']
    assert native['compiled_targets'] == [TARGET] and native['reused_baseline_units'] == 33
    assert len(native['units']) == 34 and len(native['protected_original_sha256']) == 45
    assert native['protected_original_sha256'] == baseline['protected_original_sha256']
    for p, h in native['watched_input_sha256'].items(): check(p, h)
    for p, h in native['protected_original_sha256'].items(): check(p, h)
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    assert manifest['source_sha256'] == {NAME: digest(ROOT / NAME)}
    before = check(Path(manifest['before_snapshot_root']) / NAME, BEFORE_SHA)
    candidate = check(Path(manifest['candidate_snapshot_root']) / NAME, manifest['source_sha256'][NAME])
    assert transform(before.read_text()) == candidate.read_text() == check(ROOT / NAME).read_text()
    host = read(native['host_manifest'], native['host_manifest_sha256'])
    assert host['host_regressions_passed']
    for p, h in host['checked_files_sha256'].items(): check(p, h)
    source = read(native['source_identity'], native['source_identity_sha256'])
    applied = {str(Path(source['source_root']) / name): dict(path=row['production'], sha256=row['production_sha256'])
        for name, row in source['files'].items()}
    assert native['engine_applied_copies'] == baseline['engine_applied_copies'] and len(native['engine_applied_copies']) == 7
    applied.update(native['engine_applied_copies'])
    expected = native['expected_source_and_dependency_sha256']
    live = str((ROOT / NAME).resolve())
    assert {p for p in expected.keys() & baseline['expected_source_and_dependency_sha256'].keys()
        if expected[p] != baseline['expected_source_and_dependency_sha256'][p]} == {live}
    for p, h in expected.items():
        if p in applied:
            assert applied[p]['sha256'] == h
            check(applied[p]['path'], h)
        else: check(p, h)
    old = {u['target']: u for u in baseline['units']}
    assert len(native['controls']) == 1
    control = native['controls'][0]
    assert control['target'] == TARGET
    obj = check(control['object'], old[TARGET]['candidate_sha256'])
    check(str(obj) + '.d', control['dependency_file_sha256'])
    assert compiled_dependencies(obj) == set(control['dependency_paths']) == set(old[TARGET]['dependency_paths'])
    assert isolated_compile(rule(ENGINE, TARGET), obj) == control['command']
    for unit in native['units']:
        obj = check(unit['candidate_object'], unit['candidate_sha256'])
        check(str(obj) + '.d', unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_paths'])
        assert isolated_compile(rule(Path(unit['build']), unit['target']), obj) == unit['compile_command']
        if unit['target'] != TARGET: assert unit == old[unit['target']]
    command = list(baseline['link_command'])
    assert len(native['archives']) == 3 and sum(a['unchanged_archive_reproduced_exactly'] for a in native['archives']) == 2
    for before_archive, after in zip(baseline['archives'], native['archives']):
        assert before_archive['original'] == after['original'] and after['ordered_member_payloads_verified']
        assert after['unchanged_archive_reproduced_exactly'] == (after['original'] != old[TARGET]['archive'])
        if after['unchanged_archive_reproduced_exactly']: assert before_archive['sha256'] == after['sha256']
        replace_link_input(command, Path(before_archive['path']), Path(after['path']))
    raw = check(args.native.parent / 'openmw-wp1350-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o') + 1] = str(raw)
    assert command == native['link_command'] and not any('--wrap' in x for x in command)
    check(args.native.parent / 'SHA256SUMS')
    for line in (args.native.parent / 'SHA256SUMS').read_text().splitlines():
        h, p = line.split('  ', 1); check(p, h)
    final = check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports = [json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(args.native.parent / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    check(Path(__file__))
    report = dict(work_package='WP-1350', verification_passed=True, files_rehashed=len(checked), diagnostic_only=False,
        production_candidate=True, rebuilt_native_consumers=1, reused_native_objects=33, original_consumers_reproduced_exactly=1,
        protected_originals_unchanged=45, controlled_game_objects=34, valid_imports=585, zero_inline_savres_branches=True,
        production_baseline='WP-1349', production_baseline_promoted=False, hardware_package_promoted=False,
        physical_ps3_evidence=False, native_evidence=str(args.native.resolve()), checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1350_NATIVE_AUDIT_PASS files=' + str(len(checked)) + ' rebuilt=1 retained=33 originals=45')


if __name__ == '__main__': main()
