#!/usr/bin/env python3
"""Compile four New Game diagnostic units; retain the v2.44 link inputs."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from control_new_game_units_wp1375 import BASE, BASE_SHA, ROOT, SOURCE, digest
from prepare_new_game_progress_wp1375 import CONTROL_SHA, HEADER


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--host-result', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = digest(path)
        assert expected is None or h == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == h
        checked[str(path)] = h
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    baseline = read(BASE, BASE_SHA)
    manifest_path = watch(args.source_root/'source-manifest.json')
    manifest = read(manifest_path)
    assert manifest['baseline_sha256'] == BASE_SHA and manifest['control_result_sha256'] == CONTROL_SHA
    watch(manifest['preparer'], manifest['preparer_sha256'])
    control = read(manifest['control_result'], CONTROL_SHA)
    assert all(control[k] for k in ('all_controls_reproduced_exactly', 'source_restored', 'inputs_unchanged'))
    for p, h in control['checked_files_sha256'].items(): watch(p, h)
    host = read(args.host_result)
    assert host['source_manifest_sha256'] == digest(manifest_path)
    assert all(host[k] for k in ('actual_helper_tested', 'asan_ubsan_passed',
        'open_close_failure_and_errno_preservation', 'stale_trace_replaced',
        'first_open_failure_recovery_truncates_stale_file', 'non_ps3_no_op', 'source_reconstruction_passed'))
    assert host['cross_translation_unit_record_limit'] == 96
    for p, h in host['checked_files_sha256'].items(): watch(p, h)
    controls = {p: watch(r['path'], r['sha256']) for p, r in baseline['retained_root_controls'].items()}
    engine = read(baseline['source_identity'], baseline['source_identity_sha256'])
    controls.update({str(SOURCE/p): watch(r['production'], r['production_sha256']) for p, r in engine['files'].items()})
    controls.update({p: watch(r['path'], r['sha256']) for p, r in baseline['engine_applied_copies'].items()})
    recent = read(baseline['source_manifest'], baseline['source_manifest_sha256'])
    for row in recent['files']:
        controls[str((ROOT/row['relative']).resolve())] = watch(row['candidate'], row['candidate_sha256'])
    candidates = {}
    for row in manifest['files']:
        source = str(SOURCE/row['relative'])
        controls[source] = watch(row['control'], row['control_sha256'])
        candidates[source] = watch(row['candidate'], row['candidate_sha256'])
    assert len(candidates) == len(control['units']) == 4
    watch(manifest['header']['path'], manifest['header']['sha256'])
    needed = {p for u in control['units'] for p in u['dependency_paths']}
    selected = {p: v for p, v in controls.items() if p in needed}
    for u in control['units']:
        assert u['reproduced_exactly']
        watch(u['compile_command'][0])
        watch(u['control_object'], u['expected_object_sha256'])
        watch(u['control_object']+'.d', u['generated_dependencies_sha256'])
        for p, h in u['dependency_sha256'].items(): watch(selected.get(p, p), h)
    originals = {p: Path(p).read_bytes() for p in selected}
    original_hashes = {p: digest(watch(p)) for p in originals}
    units = copy.deepcopy(baseline['units'])
    for u in units:
        watch(u['candidate_object'], u['candidate_sha256'])
        watch(u['candidate_object']+'.d', u['generated_dependencies_sha256'])
    for name in ('build.ninja', '.ninja_deps', '.ninja_log'): watch(ENGINE/name)
    watch(__file__)
    out.mkdir(parents=True)
    report = dict(work_package='WP-1375', baseline=str(BASE), baseline_sha256=BASE_SHA,
        source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path),
        control_result=manifest['control_result'], control_result_sha256=CONTROL_SHA,
        host_result=str(args.host_result.resolve()), host_result_sha256=digest(args.host_result),
        units=units, objects={}, rebuilt_game_objects=4, retained_game_objects=37,
        protected_original_sha256=original_hashes,
        restored_dependency_sources={p: dict(path=str(v), sha256=digest(v)) for p, v in selected.items()},
        original_consumers_reproduced=True, all_consumers_compiled=False, source_restored=False,
        inputs_unchanged=False, changed_inputs=[], link_passed=False, runtime_tested=False,
        hardware_freeze_resolved=False, hardware_package_promoted=False)

    def save():
        (out/'compiler-result.json').write_text(json.dumps(report, indent=2)+'\n')

    try:
        for p, source in selected.items(): shutil.copyfile(source, p)
        for u in control['units']:
            for p, h in u['dependency_sha256'].items(): assert digest(p) == h, p
        for p, source in candidates.items(): shutil.copyfile(source, p)
        for u in control['units']:
            obj = out/'objects'/Path(u['target']).name
            obj.parent.mkdir(exist_ok=True)
            command = isolated_compile(u['compile_command'], obj)
            command.insert(1, '-I'+str(args.source_root.resolve()/'candidate'))
            dependency_obj = out/'objects'/(Path(u['target']).name+'.preflight')
            preflight = isolated_compile(command, dependency_obj)
            assert preflight.count('-MD') == 1
            preflight[preflight.index('-MD')] = '-M'
            print('WP1375_CANDIDATE_BEGIN target='+u['target'], flush=True)
            subprocess.run(preflight, cwd=ENGINE, env=sdk_environment(preflight), check=True)
            deps = compiled_dependencies(dependency_obj)
            assert set(u['dependency_paths']).issubset(deps)
            assert str(args.source_root.resolve()/'candidate'/HEADER) in deps
            hashes = {p: digest(p) for p in sorted(deps)}
            for p in deps-set(u['dependency_paths']): watch(p, hashes[p])
            for p, h in u['dependency_sha256'].items():
                assert hashes[p] == (digest(candidates[p]) if p in candidates else h), p
            subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
            assert compiled_dependencies(obj) == deps
            assert all(digest(p) == h for p, h in hashes.items())
            assert digest(obj) != u['expected_object_sha256']
            data = dict(object=str(obj), sha256=digest(obj), compile_command=command,
                dependency_sha256=hashes, dependency_file_sha256=digest(str(obj)+'.d'),
                additional_dependency_paths=sorted(deps-set(u['dependency_paths'])))
            report['objects'][u['target']] = data
            replacements = [v for v in units if v['target'] == u['target']]
            assert len(replacements) <= 1
            if replacements:
                current = replacements[0]
            else:
                current = {k: u[k] for k in ('target', 'build', 'archive', 'original_object', 'original_sha256')}
                units.append(current)
            current.update(candidate_object=str(obj), candidate_sha256=data['sha256'], compile_command=command,
                dependency_paths=sorted(deps), generated_dependencies_sha256=data['dependency_file_sha256'],
                generated_dependency_closure_matched=True)
            save()
        assert len(units) == 41
        report['all_consumers_compiled'] = True
    except BaseException as error:
        report['error'] = repr(error)
        raise
    finally:
        for p, data in originals.items(): Path(p).write_bytes(data)
        report['source_restored'] = all(digest(p) == h for p, h in original_hashes.items())
        report['changed_inputs'] = [p for p, h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1375_CANDIDATE_PASS rebuilt=4 retained=37 originals_restored=1 linked=0', flush=True)


if __name__ == '__main__':
    main()
