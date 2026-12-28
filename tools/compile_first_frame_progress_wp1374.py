#!/usr/bin/env python3
"""Reproduce v2.43 and replace only its first-presentation diagnostics."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import isolated_compile, sdk_environment
from prepare_first_frame_progress_wp1374 import BASE, BASE_SHA, RELATIVE, ROOT, digest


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
        value = digest(path)
        assert expected is None or value == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == value, str(path)
        checked[str(path)] = value
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    baseline = read(BASE, BASE_SHA)
    audit = read(ROOT/'reports/renderer/wp1372-rsx-wait-native-audit-v1.json')
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    for path, expected in audit['checked_files_sha256'].items(): watch(path, expected)
    manifest = read(args.source_root/'source-manifest.json')
    assert manifest['baseline_sha256'] == BASE_SHA and manifest['work_package'] == 'WP-1374'
    watch(manifest['preparer'], manifest['preparer_sha256'])
    host = read(args.host_result)
    assert host['source_manifest_sha256'] == digest(args.source_root/'source-manifest.json')
    assert all(host[key] for key in ('actual_helpers_wait_present','asan_ubsan_passed','wp1372_wait_regressions_passed',
        'unsignaled_fences_remain_pending','missing_label_control_and_file_safe',
        'command_and_backend_progress_independent','first_flip_only','trace_and_commands_bounded',
        'source_reconstruction_passed'))
    for path, expected in host['checked_files_sha256'].items(): watch(path, expected)
    row, = manifest['files']
    assert row['relative'] == RELATIVE
    for role in ('control','candidate'): watch(row[role], row[role+'_sha256'])
    units = copy.deepcopy(baseline['units'])
    unit, = [unit for unit in units if unit['target'].endswith('/RsxRenderDevice.cpp.obj')]
    previous = copy.deepcopy(unit)
    compiled = read(baseline['compiler_result'], baseline['compiler_result_sha256'])
    old = compiled['objects'][unit['target']]['candidate']
    assert old['sha256'] == unit['candidate_sha256']
    assert compiled_dependencies(Path(old['object'])) == set(old['dependency_sha256']) == set(unit['dependency_paths'])
    assert len(units) == 39
    # The old root is intentionally kept between builds. Reconstruct only the
    # dependency closure of this translation unit, including WP1368 headers.
    controls = {path: watch(data['path'], data['sha256']) for path, data in baseline['retained_root_controls'].items()}
    previous_manifest = read(baseline['source_manifest'], baseline['source_manifest_sha256'])
    for data in previous_manifest['files']:
        assert data['relative'].startswith('platform/')
        controls[str((ROOT/data['relative']).resolve())] = watch(data['candidate'], data['candidate_sha256'])
    selected_controls = {path: controls[path] for path in unit['dependency_paths'] if path in controls}
    assert selected_controls[str((ROOT/RELATIVE).resolve())] == Path(row['control'])
    for path, expected in old['dependency_sha256'].items():
        watch(selected_controls.get(path,path), expected)
    originals = {path: Path(path).read_bytes() for path in selected_controls}
    original_hashes = {path: digest(Path(path)) for path in originals}
    for path, expected in original_hashes.items(): watch(path, expected)
    watch(__file__)
    out.mkdir(parents=True)
    report = dict(work_package='WP-1374', baseline=str(BASE), baseline_sha256=BASE_SHA,
        source_manifest=str((args.source_root/'source-manifest.json').resolve()),
        source_manifest_sha256=digest(args.source_root/'source-manifest.json'),
        host_result=str(args.host_result.resolve()), host_result_sha256=digest(args.host_result),
        selected_consumers=[[unit['build'],unit['target']]], units=units, objects={},
        original_consumers_reproduced=False, all_consumers_compiled=False,
        source_restored=False, inputs_unchanged=False, link_passed=False,
        changed_inputs=[], protected_original_sha256=original_hashes,
        retained_root_controls={p:dict(path=str(s),sha256=digest(s)) for p,s in controls.items()},
        production_baseline_promoted=False, hardware_package_promoted=False, hardware_freeze_resolved=False)

    def save():
        (out/'compiler-result.json').write_text(json.dumps(report,indent=2)+'\n')

    try:
        for target, source in selected_controls.items(): shutil.copyfile(source,target)
        for variant in ('control','candidate'):
            if variant == 'candidate': shutil.copyfile(row['candidate'],ROOT/RELATIVE)
            obj = out/variant/'RsxRenderDevice.cpp.obj'
            obj.parent.mkdir()
            command = isolated_compile(previous['compile_command'],obj)
            print('WP1374_COMPILE_BEGIN variant='+variant,flush=True)
            subprocess.run(command,cwd=unit['build'],env=sdk_environment(command),check=True)
            dependencies = compiled_dependencies(obj)
            assert dependencies == set(previous['dependency_paths'])
            hashes = {p:digest(Path(p)) for p in dependencies}
            for path, expected in old['dependency_sha256'].items():
                actual_expected = row['candidate_sha256'] if variant == 'candidate' and path == str((ROOT/RELATIVE).resolve()) else expected
                assert hashes[path] == actual_expected,path
            data = dict(object=str(obj),sha256=digest(obj),compile_command=command,
                dependency_sha256=hashes,dependency_file_sha256=digest(Path(str(obj)+'.d')))
            report['objects'].setdefault(unit['target'],{})[variant] = data
            if variant == 'control':
                assert data['sha256'] == previous['candidate_sha256']
                report['original_consumers_reproduced'] = True
            else:
                unit.update(candidate_object=str(obj),candidate_sha256=data['sha256'],compile_command=command,
                    dependency_paths=sorted(dependencies),generated_dependencies_sha256=data['dependency_file_sha256'])
            save()
        report['all_consumers_compiled'] = True
    except BaseException as error:
        report['error'] = repr(error)
        raise
    finally:
        for path, data in originals.items(): Path(path).write_bytes(data)
        report['source_restored'] = all(digest(Path(p)) == h for p,h in original_hashes.items())
        report['changed_inputs'] = [p for p,h in checked.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1374_COMPILE_PASS rebuilt=1 retained=38 control_exact=1 originals_restored=1',flush=True)


if __name__ == '__main__':
    main()
