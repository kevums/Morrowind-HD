#!/usr/bin/env python3
"""Reproduce native controls and compile explicit per-eye main-stage clears."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, RSX, PROBES, isolated_compile, sdk_environment
from control_main_scene_clear_wp1379 import BASE, BASE_SHA, ROOT, SOURCE, digest
from plan_first_person_native_build_wp1329 import recorded_dependencies


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--host-result', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--plan-only', action='store_true', help='Read-only dependency/provenance check; no source writes or compiler')
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists()
    checked = {}

    def watch(p, expected=None):
        p = Path(p).resolve(strict=True)
        h = digest(p)
        assert expected is None or h == expected, str(p)
        assert str(p) not in checked or checked[str(p)] == h, str(p)
        checked[str(p)] = h
        return p

    def read(p, expected=None):
        return json.loads(watch(p, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    audit = read(ROOT/'reports/renderer/wp1375-new-game-native-audit-v1.json')
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    for p, h in audit['checked_files_sha256'].items(): watch(p, h)
    manifest = read(args.source_root/'source-manifest.json')
    assert manifest['work_package'] == 'WP-1379' and manifest['baseline_sha256'] == BASE_SHA
    watch(manifest['preparer'], manifest['preparer_sha256'])
    control = read(manifest['control'], manifest['control_sha256'])
    assert all(control[k] for k in ('all_controls_reproduced_exactly', 'source_restored', 'inputs_unchanged'))
    for p, h in control['checked_files_sha256'].items(): watch(p, h)
    host = read(args.host_result)
    assert host['source_manifest_sha256'] == digest(args.source_root/'source-manifest.json')
    for k in ('actual_sink_methods', 'real_osg_callback', 'asan_ubsan_passed', 'empty_scene_owned',
              'one_clear_scope', 'camera_eye_frame_and_offscreen_guards', 'color_depth_stencil_masks',
              'callback_composition_and_unwind', 'shared_context_across_translation_units'):
        assert host[k], k
    for p, h in host['checked_files_sha256'].items(): watch(p, h)
    controls = {p: watch(r['path'], r['sha256']) for p, r in base['retained_root_controls'].items()}
    engine = read(base['source_identity'], base['source_identity_sha256'])
    controls.update({str(SOURCE/p): watch(r['production'], r['production_sha256'])
                     for p, r in engine['files'].items()})
    controls.update({p: watch(r['path'], r['sha256']) for p, r in base['engine_applied_copies'].items()})
    candidates = {}
    for row in manifest['files']:
        p = str((SOURCE if row['relative'].startswith('components/') else ROOT)/row['relative'])
        controls[p] = watch(row['control'], row['control_sha256'])
        candidates[p] = watch(row['candidate'], row['candidate_sha256'])
    helpers = {str(watch(r['path'], r['sha256'])) for r in manifest['helpers'].values()}
    units = copy.deepcopy(base['units'])
    assert len(units) == 41
    for u in control['units']:
        assert u['reproduced_exactly'] and not u['inherited_candidate']
        unit = {k: copy.deepcopy(u[k]) for k in ('build', 'target', 'archive', 'original_object',
                'original_sha256', 'compile_command', 'dependency_paths', 'generated_dependencies_sha256')}
        unit.update(candidate_object=u['control_object'], candidate_sha256=u['control_object_sha256'])
        units.append(unit)
    assert len(units) == 42 and len({u['target'] for u in units}) == 42
    selected = {(u['build'], u['target']) for u in units if set(candidates).intersection(u['dependency_paths'])}
    excluded = []
    for build in (ENGINE, RSX):
        for name in ('build.ninja', '.ninja_deps', '.ninja_log'): watch(build/name)
        for target, data in recorded_dependencies(build).items():
            if not set(candidates).intersection(data['paths']): continue
            assert data['valid'], target
            if build == RSX and target in PROBES:
                excluded.append(target)
            else:
                assert (str(build), target) in selected, 'Untracked consumer: '+target
    selected_units = [u for u in units if (u['build'], u['target']) in selected]
    assert len(selected_units) == 3 and {Path(u['target']).name for u in selected_units} == {
        'GameShellBootstrap.cpp.obj', 'LegacyGlRsxCommandSink.cpp.obj', 'stereomanager.cpp.obj'}
    print('WP1379_CONSUMERS count=3 excluded_probes='+str(len(excluded)), flush=True)
    old = {u['target']: copy.deepcopy(u) for u in selected_units}
    deps = set().union(*(set(u['dependency_paths']) for u in selected_units))
    applied = {p: s for p, s in controls.items() if p in deps}
    assert set(candidates) <= applied.keys()
    originals = {p: Path(p).read_bytes() for p in applied}
    hashes = {p: digest(watch(p)) for p in originals}
    for u in units:
        watch(u['candidate_object'], u['candidate_sha256'])
        watch(u['candidate_object']+'.d', u['generated_dependencies_sha256'])
    watch(__file__)
    out.mkdir(parents=True)
    report = dict(work_package='WP-1379', baseline=str(BASE), baseline_sha256=BASE_SHA,
        source_manifest=str((args.source_root/'source-manifest.json').resolve()),
        source_manifest_sha256=digest(args.source_root/'source-manifest.json'),
        control_result=manifest['control'], control_result_sha256=manifest['control_sha256'],
        host_result=str(args.host_result.resolve()), host_result_sha256=digest(args.host_result),
        units=units, control_units=old, selected_consumers=sorted(selected), excluded_probe_targets=excluded,
        objects={}, original_consumers_reproduced=False, all_consumers_compiled=False,
        source_restored=False, inputs_unchanged=False, link_passed=False, changed_inputs=[],
        protected_original_sha256=hashes,
        restored_dependency_sources={p: dict(path=str(s), sha256=digest(s)) for p, s in applied.items()},
        rebuilt_game_objects=3, retained_game_objects=39, runtime_tested=False,
        hardware_freeze_resolved=False, production_baseline_promoted=False, hardware_package_promoted=False)

    def save():
        (out/'compiler-result.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())

    if args.plan_only:
        report['plan_only'] = True
        report['source_restored'] = all(digest(p) == h for p, h in hashes.items())
        report['changed_inputs'] = [p for p, h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        save()
        assert report['source_restored'] and report['inputs_unchanged']
        print('WP1379_READ_ONLY_PLAN_PASS consumers=3 retained=39 compilation_performed=0', flush=True)
        return

    try:
        for p, s in applied.items(): shutil.copyfile(s, p)
        for variant in ('control', 'candidate'):
            if variant == 'candidate':
                for p, s in candidates.items(): shutil.copyfile(s, p)
            for unit in selected_units:
                previous = old[unit['target']]
                obj = out/variant/Path(unit['target']).name
                obj.parent.mkdir(exist_ok=True)
                command = isolated_compile(previous['compile_command'], obj)
                print('WP1379_COMPILE_BEGIN variant='+variant+' unit='+obj.name, flush=True)
                subprocess.run(command, cwd=unit['build'], env=sdk_environment(command), check=True)
                dependencies = compiled_dependencies(obj)
                before = set(previous['dependency_paths'])
                if variant == 'control':
                    assert dependencies == before and digest(obj) == previous['candidate_sha256'], obj.name
                else:
                    assert before < dependencies and helpers.intersection(dependencies), obj.name
                    allowed = helpers | {str(ROOT/'platform/ps3/renderer/NativeColorWriteMask.hpp')}
                    assert all(not p.startswith(str(ROOT)+'/') or p in allowed for p in dependencies-before)
                    prior = report['objects'][unit['target']]['control']['dependency_sha256']
                    for p, h in prior.items():
                        assert digest(p) == (digest(candidates[p]) if p in candidates else h), p
                    for p in dependencies-before: watch(p)
                data = dict(object=str(obj), sha256=digest(obj), compile_command=command,
                    dependency_sha256={p: digest(p) for p in sorted(dependencies)},
                    dependency_file_sha256=digest(str(obj)+'.d'), added_dependencies=sorted(dependencies-before))
                report['objects'].setdefault(unit['target'], {})[variant] = data
                if variant == 'candidate':
                    unit.update(candidate_object=str(obj), candidate_sha256=data['sha256'], compile_command=command,
                        dependency_paths=sorted(dependencies), generated_dependencies_sha256=data['dependency_file_sha256'])
                save()
            if variant == 'control': report['original_consumers_reproduced'] = True
        report['all_consumers_compiled'] = True
    except BaseException as error:
        report['error'] = repr(error)
        raise
    finally:
        for p, data in originals.items(): Path(p).write_bytes(data)
        report['source_restored'] = all(digest(p) == h for p, h in hashes.items())
        report['changed_inputs'] = [p for p, h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1379_COMPILE_PASS rebuilt=3 retained=39 controls_exact=1 source_restored=1', flush=True)


if __name__ == '__main__': main()
