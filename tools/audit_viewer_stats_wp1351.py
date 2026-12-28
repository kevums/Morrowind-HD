#!/usr/bin/env python3
"""Verify the diagnostic viewer observer and retained production dependencies."""
import argparse
import json
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile
from prepare_viewer_stats_wp1351 import BASELINE, BASELINE_SHA, SOURCE, NAME, TARGET, SOURCE_SHA, OBJECT_SHA, HEADERS, transform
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
    assert native['work_package'] == 'WP-1351' and native['baseline_sha256'] == BASELINE_SHA and native['diagnostic_only'] and not native['production_candidate'] and not native['production_baseline_promoted']
    assert all(native[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled', 'link_passed', 'inputs_unchanged', 'source_restored', 'engine_source_overlays_applied'))
    assert not native['changed_inputs'] and not native['allocation_wrappers_linked']
    assert set(native['compiled_targets']) == {TARGET} and native['reused_baseline_units'] == 33
    assert len(native['units']) == 34 and len(native['protected_original_sha256']) == 46
    for p, h in native['watched_input_sha256'].items(): check(p, h)
    for p, h in native['protected_original_sha256'].items(): check(p, h)
    check(SOURCE / NAME, SOURCE_SHA); check(ENGINE / TARGET, OBJECT_SHA)
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    assert manifest['targets'] == {NAME: TARGET}
    for name in HEADERS:
        check(ROOT / name, manifest['source_sha256'][name])
        check(Path(manifest['candidate_snapshot_root']) / name, manifest['source_sha256'][name])
    assert transform((Path(manifest['before_snapshot_root']) / NAME).read_text()) == (Path(manifest['candidate_snapshot_root']) / NAME).read_text()
    source = read(native['source_identity'], native['source_identity_sha256'])
    applied = {str(SOURCE / name): dict(path=row['production'], sha256=row['production_sha256']) for name, row in source['files'].items()}
    for p, row in baseline['engine_applied_copies'].items():
        if p != str(SOURCE / NAME): assert native['engine_applied_copies'][p] == row
    assert set(native['engine_applied_copies']) == set(baseline['engine_applied_copies'])
    applied.update(native['engine_applied_copies'])
    for name in manifest['targets']:
        check(Path(manifest['before_snapshot_root']) / name, manifest['engine_before_sha256'][name])
        check(Path(manifest['candidate_snapshot_root']) / name, manifest['engine_candidate_sha256'][name])
    for p, h in native['expected_source_and_dependency_sha256'].items():
        if p in applied:
            assert applied[p]['sha256'] == h
            check(applied[p]['path'], h)
        else: check(p, h)
    old = {u['target']: u for u in baseline['units']}
    assert len(native['controls']) == 1
    for control in native['controls']:
        target = control['target']
        expected = old[target]['candidate_sha256']
        obj = check(control['object'], expected)
        check(str(obj) + '.d', control['dependency_file_sha256'])
        assert compiled_dependencies(obj) == set(control['dependency_paths'])
        assert isolated_compile(rule(ENGINE, target), obj) == control['command']
    for unit in native['units']:
        obj = check(unit['candidate_object'], unit['candidate_sha256'])
        check(str(obj) + '.d', unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_paths'])
        assert isolated_compile(rule(Path(unit['build']), unit['target']), obj) == unit['compile_command']
        if unit['target'] != TARGET: assert unit == old[unit['target']]
    command = list(baseline['link_command'])
    assert len(native['archives']) == 3 and sum(a['unchanged_archive_reproduced_exactly'] for a in native['archives']) == 2
    for before, after in zip(baseline['archives'], native['archives']):
        assert before['original'] == after['original'] and after['ordered_member_payloads_verified']
        if after['unchanged_archive_reproduced_exactly']: assert before['sha256'] == after['sha256']
        replace_link_input(command, Path(before['path']), Path(after['path']))
    raw = check(args.native.parent / 'openmw-wp1351-v1-raw.elf', native['raw_sha256'])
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
    report = dict(work_package='WP-1351', verification_passed=True, files_rehashed=len(checked), diagnostic_only=True, production_candidate=False,
        rebuilt_native_consumers=1, reused_native_objects=33, original_consumers_reproduced_exactly=1,
        protected_originals_unchanged=46, controlled_game_objects=34, valid_imports=585, zero_inline_savres_branches=True,
        production_baseline='WP-1350', production_baseline_promoted=False, hardware_package_promoted=False,
        physical_ps3_evidence=False, native_evidence=str(args.native.resolve()), checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1351_NATIVE_AUDIT_PASS files=' + str(len(checked)) + ' rebuilt=1 retained=33 originals=46')


if __name__ == '__main__':
    main()
