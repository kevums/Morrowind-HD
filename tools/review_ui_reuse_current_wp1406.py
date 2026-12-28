#!/usr/bin/env python3
"""Verify the current UI source rebase, real-body host proof and native consumers."""
import json
from pathlib import Path

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, RSX, PROBES, isolated_compile
from plan_first_person_native_build_wp1329 import recorded_dependencies
from prepare_ui_reuse_current_wp1406 import (
    ROOT, BASE, BASE_SHA, AUDIT, AUDIT_SHA, SEAL, SEAL_SHA,
    HEADER, BACKEND, DEVICE, digest, header, backend, foreign_bindings, invalidate_methods,
)


def main():
    out = ROOT/'reports/renderer/wp1406-ui-reuse-current-review-v1.json'
    assert not out.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = checked.get(str(path)) or digest(path)
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    prior = read(AUDIT, AUDIT_SHA)
    seal = read(SEAL, SEAL_SHA)
    assert prior['verification_passed'] and prior['native_identity_sha256'] == BASE_SHA
    assert seal['candidate_sealed'] and seal['native_session_closed'] and seal['linked']
    for path, value in prior['checked_files_sha256'].items():
        watch(path, value)
    compiled_path = ROOT/'artifacts/diagnostics/wp1406-ui-reuse-current-native-objects-v2/compiler-result.json'
    compiled = read(compiled_path)
    assert compiled['work_package'] == 'WP-1406' and compiled['baseline_sha256'] == BASE_SHA
    assert all(compiled[key] for key in ('original_consumers_reproduced', 'all_consumers_compiled',
        'source_restored', 'inputs_unchanged'))
    assert not compiled['changed_inputs'] and not compiled['link_passed']
    for name in ('watched_input_sha256', 'protected_original_sha256'):
        for path, value in compiled[name].items():
            watch(path, value)
    manifest = read(compiled['source_manifest'], compiled['source_manifest_sha256'])
    assert manifest['baseline_sha256'] == BASE_SHA and manifest['root_untouched']
    assert manifest['native_audit_sha256'] == AUDIT_SHA and manifest['native_seal_sha256'] == SEAL_SHA
    for path, value in manifest['checked_files_sha256'].items():
        watch(path, value)
    for path, value in manifest['protected_root_sha256'].items():
        watch(path, value)
    host = read(compiled['host_result'], compiled['host_result_sha256'])
    assert host['work_package'] == 'WP-1406' and host['source_manifest_sha256'] == compiled['source_manifest_sha256']
    assert all(host[key] for key in ('actual_submit_ui', 'actual_handle_lookup', 'actual_header_fields',
        'actual_surface_invalidation', 'all_non_program_commands_identical',
        'program_state_at_every_draw_identical', 'asan_ubsan_passed'))
    assert host['texture_binding_boundary_mocked'] and not host['gpu_rendered']
    for path, value in host['checked_files_sha256'].items():
        watch(path, value)
    assert host['summaries'] == {
        'control': dict(program_binds=787, inventory_program_binds=537, draws=786, commands=28173),
        'candidate': dict(program_binds=126, inventory_program_binds=1, draws=786, commands=28173)}

    controls = dict(base['retained_root_controls'])
    latest = read(base['source_manifest'], base['source_manifest_sha256'])
    for row in latest['files']:
        controls[str(ROOT/row['relative'])] = dict(path=row['candidate'], sha256=row['candidate_sha256'])
    assert compiled['retained_root_controls'] == controls
    engine_identity = read(base['source_identity'], base['source_identity_sha256'])
    engine_controls = {str(Path(engine_identity['source_root'])/name):
        dict(path=row['production'], sha256=row['production_sha256'])
        for name, row in engine_identity['files'].items()}
    engine_controls.update(base['engine_applied_copies'])
    retained = {**engine_controls, **controls}
    for row in retained.values():
        watch(row['path'], row['sha256'])
    for name in ('protected_original_sha256', 'input_sha256'):
        for path, value in engine_identity[name].items():
            watch(path, value)
    for name, row in engine_identity['files'].items():
        watch(Path(engine_identity['source_root'])/name, row['original_sha256'])
    assert manifest['retained_engine_sources'] == base['engine_applied_copies']
    changed = {str(ROOT/row['relative']): row for row in manifest['files']}
    assert set(changed) == {str(ROOT/rel) for rel in (HEADER, BACKEND, DEVICE)}
    for path, row in changed.items():
        a = watch(row['control'], row['control_sha256'])
        b = watch(row['candidate'], row['candidate_sha256'])
        assert controls[path] == dict(path=str(a), sha256=digest(a))
        source = a.read_text()
        if row['relative'] == HEADER:
            expected = header(source)
        elif row['relative'] == BACKEND:
            expected, names = backend(source)
            assert names == manifest['invalidation_methods'][BACKEND]
        else:
            names = foreign_bindings(source, 'RsxRenderDevice')
            expected = invalidate_methods(source, 'RsxRenderDevice', names,
                'mNativeWorld.invalidateUiProgramBinding();')
            assert names == manifest['invalidation_methods'][DEVICE]
            assert expected.replace('        mNativeWorld.invalidateUiProgramBinding();\n', '') == source
        assert expected.encode() == b.read_bytes()

    old = {(u['build'], u['target']): u for u in base['units']}
    current = {(u['build'], u['target']): u for u in compiled['units']}
    assert len(old) == len(current) == 45 and set(old) == set(current)
    selected = {key for key, u in old.items() if set(changed).intersection(u['dependency_paths'])}
    excluded = []
    for build in (ENGINE, RSX):
        for name in ('build.ninja', '.ninja_deps', '.ninja_log'):
            watch(build/name)
        for target, data in recorded_dependencies(build).items():
            if not set(changed).intersection(data['paths']):
                continue
            assert data['valid']
            if build == RSX and target in PROBES:
                excluded.append(target)
            else:
                assert (str(build), target) in old
                selected.add((str(build), target))
    assert len(selected) == 4
    assert sorted(map(list, selected)) == sorted(compiled['selected_consumers'])
    assert sorted(excluded) == sorted(compiled['excluded_probe_targets'])
    assert set(compiled['objects']) == {target for _, target in selected}
    assert all(current[key] == old[key] for key in current if key not in selected)
    differences = {}
    for key in sorted(selected):
        u = current[key]
        pair = compiled['objects'][key[1]]
        assert set(pair) == {'control', 'candidate'}
        assert pair['control']['sha256'] == old[key]['candidate_sha256']
        assert u['candidate_sha256'] == pair['candidate']['sha256']
        for variant, row in pair.items():
            obj = watch(row['object'], row['sha256'])
            watch(str(obj)+'.d', row['dependency_file_sha256'])
            watch(str(obj)+'.preflight.d')
            assert row['compile_command'] == isolated_compile(old[key]['compile_command'], obj)
            assert compiled_dependencies(obj) == set(row['dependency_sha256']) == set(old[key]['dependency_paths'])
            assert compiled_dependencies(Path(str(obj)+'.preflight')) == set(row['dependency_sha256'])
            for path, value in row['dependency_sha256'].items():
                if variant == 'candidate' and path in changed:
                    watch(changed[path]['candidate'], value)
                else:
                    watch(retained.get(path, {}).get('path', path), value)
        a, b = pair['control']['dependency_sha256'], pair['candidate']['dependency_sha256']
        delta = {path for path in a if a[path] != b[path]}
        assert delta == set(changed).intersection(a)
        differences[key[1]] = sorted(delta)
    for u in current.values():
        obj = watch(u['candidate_object'], u['candidate_sha256'])
        watch(str(obj)+'.d', u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(u['dependency_paths'])
    for kind in ('host', 'compile'):
        derivation = read(ROOT/f'reports/input/wp1406-{kind}-tool-derivation-v1.json')
        text = watch(derivation['source'], derivation['source_sha256']).read_text()
        for edit in derivation['changes']:
            assert text.count(edit['old']) == edit['count']
            text = text.replace(edit['old'], edit['new'])
        assert text.encode() == watch(derivation['output'], derivation['output_sha256']).read_bytes()
        watch(ROOT/f'tools/derive_ui_reuse_{kind}_wp1406.py')
    derivation = read(ROOT/'reports/input/wp1406-compile-v2-tool-derivation-v1.json')
    text = watch(derivation['source'], derivation['source_sha256']).read_text()
    for edit in derivation['changes']:
        assert text.count(edit['old']) == edit['count']
        text = text.replace(edit['old'], edit['new'])
    assert text.encode() == watch(derivation['output'], derivation['output_sha256']).read_bytes()
    failed = read(derivation['failed_attempt'], derivation['failed_attempt_sha256'])
    assert failed['source_restored'] and failed['inputs_unchanged'] and not failed['objects']
    assert 'SameFileError' in failed['error']
    watch(ROOT/'tools/derive_ui_reuse_compile_v2_wp1406.py')
    watch(__file__)
    report = dict(work_package='WP-1406', verification_passed=True, baseline_sha256=BASE_SHA,
        source_manifest=compiled['source_manifest'], source_manifest_sha256=compiled['source_manifest_sha256'],
        compiler_result=str(compiled_path), compiler_result_sha256=digest(compiled_path),
        host_result=compiled['host_result'], host_result_sha256=compiled['host_result_sha256'],
        real_ui_bodies_host_tested=True, command_streams_equal=True, asan_ubsan=True,
        controls_reproduced_exactly=True, rebuilt_consumers=4, retained_objects=41,
        dependency_closure_verified=True, changed_dependencies=differences,
        source_restored=True, retained_composition_order=True, retained_engine_sources=True,
        derivation_reconstructed=True, failed_v1_preserved_and_restored=True, checked_files_sha256=checked,
        linked=False, gpu_rendered=False, runtime_tested=False, physical_ps3_tested=False,
        hardware_fps_gain_demonstrated=False, hardware_freeze_resolved=False,
        production_baseline_promoted=False, hardware_package_promoted=False)
    out.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1406_REVIEW_PASS rebuilt=4 retained=41 files='+str(len(checked)), flush=True)


if __name__ == '__main__':
    main()
