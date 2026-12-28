#!/usr/bin/env python3
"""Independently verify compiled diagnostic units without claiming a linked build."""
import argparse
import json
from pathlib import Path
import struct

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import isolated_compile
from control_new_game_units_wp1375 import BASE, BASE_SHA, SOURCE, digest
from prepare_new_game_progress_wp1375 import CONTROL_SHA, HEADER


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler-result', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        actual = digest(path)
        assert expected is None or actual == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == actual
        checked[str(path)] = actual
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    result = read(args.compiler_result)
    assert result['work_package'] == 'WP-1375' and result['baseline_sha256'] == BASE_SHA
    assert all(result[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled', 'source_restored', 'inputs_unchanged'))
    assert not result['changed_inputs'] and not result['link_passed'] and not result['runtime_tested']
    assert not result['hardware_freeze_resolved'] and not result['hardware_package_promoted']
    assert result['rebuilt_game_objects'] == 4 and result['retained_game_objects'] == 37
    for p, h in result['watched_input_sha256'].items(): watch(p, h)
    for p, h in result['protected_original_sha256'].items(): watch(p, h)
    control = read(result['control_result'], CONTROL_SHA)
    controls = {u['target']: u for u in control['units']}
    assert len(controls) == 4 and set(result['objects']) == set(controls)
    assert control['all_controls_reproduced_exactly'] and control['source_restored'] and control['inputs_unchanged']
    for p, h in control['checked_files_sha256'].items(): watch(p, h)
    manifest = read(result['source_manifest'], result['source_manifest_sha256'])
    watch(manifest['preparer'], manifest['preparer_sha256'])
    candidates = {str(SOURCE/r['relative']): watch(r['candidate'], r['candidate_sha256']) for r in manifest['files']}
    originals = {str(SOURCE/r['relative']): watch(r['control'], r['control_sha256']) for r in manifest['files']}
    header = watch(manifest['header']['path'], manifest['header']['sha256'])
    assert manifest['header']['relative'] == HEADER and set(candidates) == {u['source'] for u in controls.values()}
    host = read(result['host_result'], result['host_result_sha256'])
    assert host['source_manifest_sha256'] == result['source_manifest_sha256']
    assert all(host[k] for k in ('asan_ubsan_passed', 'actual_helper_tested',
        'first_open_failure_recovery_truncates_stale_file', 'source_reconstruction_passed', 'non_ps3_no_op'))
    assert host['cross_translation_unit_record_limit'] == 96 and not host['original_game_methods_executed']
    for p, h in host['checked_files_sha256'].items(): watch(p, h)
    restored = {p: watch(r['path'], r['sha256']) for p, r in result['restored_dependency_sources'].items()}
    previous = {u['target']: u for u in base['units']}
    current = {u['target']: u for u in result['units']}
    assert len(current) == 41 and set(current) == set(previous) | set(controls)
    retained = set(current)-set(controls)
    assert len(retained) == 37 and all(current[t] == previous[t] for t in retained)
    for target, u in controls.items():
        assert u['reproduced_exactly']
        watch(u['control_object'], u['expected_object_sha256'])
        watch(u['control_object']+'.d', u['generated_dependencies_sha256'])
        assert compiled_dependencies(Path(u['control_object'])) == set(u['dependency_paths'])
        expected_object = previous[target]['candidate_sha256'] if target in previous else u['original_sha256']
        assert u['control_object_sha256'] == u['expected_object_sha256'] == expected_object
        for p, h in u['dependency_sha256'].items(): watch(originals.get(p, restored.get(p, p)), h)
        data = result['objects'][target]
        obj = watch(data['object'], data['sha256'])
        watch(str(obj)+'.d', data['dependency_file_sha256'])
        actual_deps = compiled_dependencies(obj)
        assert actual_deps == set(data['dependency_sha256']) == set(current[target]['dependency_paths'])
        assert set(u['dependency_paths']).issubset(actual_deps)
        assert sorted(actual_deps-set(u['dependency_paths'])) == data['additional_dependency_paths']
        assert str(header) in actual_deps
        for p, h in data['dependency_sha256'].items(): watch(candidates.get(p, restored.get(p, p)), h)
        changed = {p for p in u['dependency_paths'] if data['dependency_sha256'][p] != u['dependency_sha256'][p]}
        assert changed == {u['source']}
        command = isolated_compile(u['compile_command'], obj)
        command.insert(1, '-I'+str(Path(result['source_manifest']).parent/'candidate'))
        assert command == data['compile_command'] == current[target]['compile_command']
        assert current[target]['candidate_object'] == str(obj) and current[target]['candidate_sha256'] == data['sha256']
        elf = obj.read_bytes()
        assert elf[:6] == b'\x7fELF\x02\x02' and struct.unpack_from('>HH', elf, 16) == (1, 21)
    for unit in current.values():
        watch(unit['candidate_object'], unit['candidate_sha256'])
        watch(unit['candidate_object']+'.d', unit['generated_dependencies_sha256'])
    watch(__file__)
    report = dict(work_package='WP-1375', verification_passed=True, diagnostic_only=True,
        compiler_result=str(args.compiler_result.resolve()), compiler_result_sha256=digest(args.compiler_result),
        exact_controls=4, compiled_diagnostic_units=4, retained_units=37, native_objects_ppc64_big_endian=True,
        source_restored=True, host_asan_ubsan_passed=True, first_open_recovery_tested=True,
        link_passed=False, runtime_tested=False, physical_ps3_evidence=False, hardware_freeze_resolved=False,
        hardware_package_promoted=False, files_rehashed=len(checked), checked_files_sha256=checked)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print('WP1375_OBJECT_AUDIT_PASS compiled=4 retained=37 files='+str(len(checked)), flush=True)


if __name__ == '__main__':
    main()
