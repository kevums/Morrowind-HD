#!/usr/bin/env python3
"""Independently audit native per-eye clear objects, link inputs and restoration."""
import argparse
import json
from pathlib import Path
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, RSX, PROBES, isolated_compile
from control_main_scene_clear_wp1379 import BASE, BASE_SHA, ROOT, SOURCE, digest
from plan_first_person_native_build_wp1329 import recorded_dependencies


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}

    def watch(p, expected=None):
        p = Path(p).resolve(strict=True)
        h = checked.get(str(p)) or digest(p)
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h
        return p

    def read(p, expected=None):
        return json.loads(watch(p, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    prior = read(ROOT/'reports/renderer/wp1375-new-game-native-audit-v1.json')
    assert prior['verification_passed'] and prior['native_identity_sha256'] == BASE_SHA
    for p, h in prior['checked_files_sha256'].items(): watch(p, h)
    native = read(args.native)
    compiled = read(native['compiler_result'], native['compiler_result_sha256'])
    assert native['work_package'] == compiled['work_package'] == 'WP-1379'
    assert native['baseline_sha256'] == compiled['baseline_sha256'] == BASE_SHA
    assert native['link_passed'] and native['experimental_candidate'] and not native['runtime_tested']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (3, 39)
    for r in (native, compiled):
        assert all(r[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled',
                                 'source_restored', 'inputs_unchanged'))
        assert not r['changed_inputs'] and not r['hardware_freeze_resolved']
        for p, h in r['watched_input_sha256'].items(): watch(p, h)
        for p, h in r['protected_original_sha256'].items(): watch(p, h)
    assert native['units'] == compiled['units'] and native['objects'] == compiled['objects']
    old = {u['target']: u for u in base['units']}
    new = {u['target']: u for u in native['units']}
    targets = set(compiled['objects'])
    assert len(old) == 41 and len(new) == 42 and set(old) < set(new)
    assert {Path(t).name for t in set(new)-set(old)} == {'stereomanager.cpp.obj'}
    assert {Path(t).name for t in targets} == {
        'GameShellBootstrap.cpp.obj', 'LegacyGlRsxCommandSink.cpp.obj', 'stereomanager.cpp.obj'}
    assert all(new[t] == old[t] for t in new if t not in targets)
    assert {tuple(r) for r in compiled['selected_consumers']} == {(new[t]['build'], t) for t in targets}
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    control = read(native['control_result'], native['control_result_sha256'])
    assert control['all_controls_reproduced_exactly'] and control['source_restored'] and control['inputs_unchanged']
    controls = {p: watch(r['path'], r['sha256']) for p, r in compiled['restored_dependency_sources'].items()}
    candidates = {}
    for row in manifest['files']:
        a, b = watch(row['control'], row['control_sha256']), watch(row['candidate'], row['candidate_sha256'])
        p = str((SOURCE if row['relative'].startswith('components/') else ROOT)/row['relative'])
        assert controls[p] == a and a.read_bytes() != b.read_bytes()
        candidates[p] = b
    helpers = {str(watch(r['path'], r['sha256'])) for r in manifest['helpers'].values()}
    host = read(native['host_result'], native['host_result_sha256'])
    assert host['source_manifest_sha256'] == native['source_manifest_sha256']
    assert host['profiles'] == 3 and host['legacy_cases'] == 8
    for k in ('actual_sink_methods', 'real_osg_callback', 'asan_ubsan_passed', 'empty_scene_owned',
              'one_clear_scope', 'camera_eye_frame_and_offscreen_guards', 'color_depth_stencil_masks',
              'callback_composition_and_unwind', 'shared_context_across_translation_units'):
        assert host[k], k
    expected_controls = dict(base['retained_root_controls'])
    expected_engine = dict(base['engine_applied_copies'])
    for p, source in candidates.items():
        destination = expected_engine if Path(p).is_relative_to(SOURCE) else expected_controls
        destination[p] = dict(path=str(source), sha256=digest(source))
    for p in helpers: expected_controls[p] = dict(path=p, sha256=digest(p))
    assert native['retained_root_controls'] == expected_controls
    assert native['engine_applied_copies'] == expected_engine
    assert len(control['units']) == 1
    stereo = control['units'][0]
    for target in targets:
        previous = compiled['control_units'][target]
        if target in old:
            assert previous == old[target]
        else:
            assert target == stereo['target']
            assert previous['candidate_sha256'] == stereo['expected_object_sha256'] == stereo['control_object_sha256']
            for k in ('original_object', 'original_sha256', 'archive', 'build', 'compile_command', 'dependency_paths'):
                assert previous[k] == stereo[k], k
        for role in ('control', 'candidate'):
            r = compiled['objects'][target][role]
            obj = watch(r['object'], r['sha256'])
            watch(str(obj)+'.d', r['dependency_file_sha256'])
            deps = compiled_dependencies(obj)
            assert deps == set(r['dependency_sha256'])
            assert r['compile_command'] == isolated_compile(previous['compile_command'], obj)
            before = set(previous['dependency_paths'])
            if role == 'control':
                assert deps == before and r['sha256'] == previous['candidate_sha256']
            else:
                assert before < deps and helpers.intersection(deps)
                assert sorted(deps-before) == r['added_dependencies']
                allowed = helpers | {str(ROOT/'platform/ps3/renderer/NativeColorWriteMask.hpp')}
                assert all(not p.startswith(str(ROOT)+'/') or p in allowed for p in deps-before)
                prior_deps = compiled['objects'][target]['control']['dependency_sha256']
                assert {p for p, h in prior_deps.items() if r['dependency_sha256'][p] != h} == {
                    p for p in prior_deps if p in candidates}
                assert new[target]['candidate_object'] == str(obj) and new[target]['candidate_sha256'] == r['sha256']
            for p, h in r['dependency_sha256'].items():
                watch(candidates[p] if role == 'candidate' and p in candidates else controls.get(p, p), h)
    exclusions = []
    for build in (ENGINE, RSX):
        for target, data in recorded_dependencies(build).items():
            if not set(candidates).intersection(data['paths']): continue
            assert data['valid'], target
            if build == RSX and target in PROBES:
                exclusions.append(target)
            else:
                assert target in targets and new[target]['build'] == str(build)
    assert sorted(exclusions) == sorted(compiled['excluded_probe_targets'])
    for unit in new.values():
        obj = watch(unit['candidate_object'], unit['candidate_sha256'])
        watch(str(obj)+'.d', unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_paths'])
        if set(candidates).intersection(unit['dependency_paths']): assert unit['target'] in targets
    for key in ('source_identity', 'source_identity_sha256', 'retained_ui_header_manifest',
                'retained_ui_header_manifest_sha256', 'sdl_archive', 'sdl_archive_sha256',
                'sdl_replaced_members', 'sdl_retained_members', 'controller_reconnect_retained'):
        assert native[key] == base[key], key
    assert len(native['archives']) == len(base['archives']) == 3
    command = list(base['link_command'])
    for t in targets:
        if new[t]['archive'] is None:
            replace_link_input(command, Path(old[t]['candidate_object']), Path(new[t]['candidate_object']))
    for before, after in zip(base['archives'], native['archives']):
        assert before['original'] == after['original'] and after['ordered_members_verified']
        assert before['member_count'] == after['member_count'] and after['control_reproduced_exactly']
        assert after['control_sha256'] == before['sha256']
        replacements = sorted(Path(u['candidate_object']).name for u in new.values() if u['archive'] == after['original'])
        assert after['replaced_members'] == replacements
        unchanged = all(new[t]['archive'] != after['original'] for t in targets)
        assert after['baseline_reproduced_exactly'] == unchanged
        if unchanged: assert before['sha256'] == after['sha256']
        replace_link_input(command, Path(before['path']), Path(after['path']))
    directory = args.native.resolve().parent
    raw = watch(directory/'openmw-wp1379-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o')+1] = str(raw)
    assert command == native['link_command']
    symbols = subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')), '-C', str(raw)], text=True).splitlines()
    suffix = 'OpenMWPS3::Renderer::mainSceneClearContext()::context'
    found = [s for s in symbols if s.endswith(suffix)]
    assert native['shared_clear_context_verified'] and found == [native['shared_clear_context_symbol']]
    assert found[0].split()[1] != 'U'
    for line in watch(directory/'SHA256SUMS').read_text().splitlines():
        h, p = line.split('  ', 1)
        watch(p, h)
    final = watch(directory/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports = [json.loads(s) for s in final.splitlines() if s.startswith('{') and 'import_count_total' in s]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(directory/'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    watch(ROOT/'scripts/link-main-scene-clear-wp1379.sh')
    watch(__file__)
    result = dict(work_package='WP-1379', verification_passed=True, experimental_candidate=True,
        native_identity=str(args.native.resolve()), native_identity_sha256=digest(args.native),
        rebuilt_game_objects=3, retained_game_objects=39, controls_reproduced_exactly=True,
        shared_clear_context_verified=True, dependency_closure_verified=True,
        import_count=585, source_restored=True, eboot_sha256=digest(directory/'EBOOT.BIN'),
        linked_sha256=digest(directory/'openmw-wp1379-v1-linked.elf'), files_rehashed=len(checked),
        runtime_tested=False, physical_ps3_evidence=False, hardware_freeze_resolved=False,
        production_baseline_promoted=False, hardware_package_promoted=False, checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1379_NATIVE_AUDIT_PASS rebuilt=3 retained=39 files='+str(len(checked)), flush=True)


if __name__ == '__main__': main()
