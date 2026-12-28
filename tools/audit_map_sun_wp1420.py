"""Audit the isolated PS3 map-sun object without promoting an untested image."""
import json
from pathlib import Path
import subprocess

from prepare_map_sun_wp1420 import ROOT, BASE, BASE_SHA, OUT as SOURCE, digest, transform


def main():
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = digest(path)
        assert expected is None or expected == h, str(path)
        checked[str(path)] = h
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    manifest_path = SOURCE/'source-manifest.json'
    manifest = read(manifest_path)
    host_path = ROOT/'artifacts/diagnostics/wp1420-map-sun-host-v3/result.json'
    host = read(host_path)
    assert host['host_tests_passed'] and host['asan_ubsan_passed']
    assert host['source_manifest_sha256'] == digest(manifest_path)
    for path, h in host['checked_files_sha256'].items(): watch(path, h)
    compiler_path = ROOT/'artifacts/diagnostics/wp1420-map-sun-native-objects-v1/compiler-result.json'
    compiler = read(compiler_path)
    assert compiler['baseline_sha256'] == BASE_SHA
    assert compiler['source_manifest_sha256'] == digest(manifest_path)
    assert compiler['host_result_sha256'] == digest(host_path)
    assert all(compiler[key] for key in ('original_consumers_reproduced', 'all_consumers_compiled',
        'source_restored', 'inputs_unchanged'))
    assert not compiler['changed_inputs'] and not compiler['link_passed']
    for key in ('watched_input_sha256', 'protected_original_sha256'):
        for path, h in compiler[key].items(): watch(path, h)
    old = {row['target']: row for row in base['units']}
    new = {row['target']: row for row in compiler['units']}
    assert old.keys() == new.keys() and len(old) == 52
    assert len(compiler['objects']) == len(compiler['selected_consumers']) == 1
    target, = compiler['objects']
    assert target.endswith('/OsgRenderLeafBridge.cpp.obj')
    assert all(new[key] == old[key] for key in old if key != target)
    objects = compiler['objects'][target]
    watch(objects['control']['object'], old[target]['candidate_sha256'])
    watch(objects['candidate']['object'], new[target]['candidate_sha256'])
    assert objects['candidate']['sha256'] != objects['control']['sha256']
    assert set(objects['candidate']['dependency_sha256']) == set(objects['control']['dependency_sha256'])
    changed_dependencies = [path for path, h in objects['candidate']['dependency_sha256'].items()
        if h != objects['control']['dependency_sha256'][path]]
    assert changed_dependencies == [str(ROOT/'platform/ps3/osg/OsgRenderLeafBridge.cpp')]
    row, = manifest['files']
    before = watch(row['control'], row['control_sha256']).read_text()
    after = watch(row['candidate'], row['candidate_sha256']).read_text()
    assert transform(before) == after
    for row in new.values():
        watch(row['candidate_object'], row['candidate_sha256'])
        watch(row['candidate_object']+'.d', row['generated_dependencies_sha256'])
    tool = watch(Path(objects['candidate']['compile_command'][0]).with_name('ppu-size'))
    sizes = subprocess.check_output([str(tool), objects['control']['object'], objects['candidate']['object']], text=True)
    lines = sizes.splitlines()
    old_size, new_size = [list(map(int, line.split()[:3])) for line in lines[1:]]
    assert old_size[1:] == new_size[1:], 'Static data or BSS unexpectedly grew'
    watch(__file__)
    result = dict(work_package='WP-1420', native_object_verification_passed=True,
        original_control_reproduced_exactly=True, rebuilt_objects=1, retained_objects=51,
        only_source_dependency_changed=True, source_restored=True, inputs_unchanged=True,
        compiler_result=str(compiler_path), compiler_result_sha256=digest(compiler_path),
        candidate_object=objects['candidate']['object'], candidate_object_sha256=objects['candidate']['sha256'],
        control_object_sha256=objects['control']['sha256'], size_output=sizes,
        text_delta=new_size[0]-old_size[0], data_delta=0, bss_delta=0,
        host_tests_passed=True, linked=False, native_runtime_tested=False,
        map_visual_fix_verified=False, physical_ps3_tested=False, hardware_package_changed=False,
        checked_files_sha256=checked)
    target = ROOT/'reports/renderer/wp1420-map-sun-native-audit-v1.json'
    assert not target.exists()
    target.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1420_OBJECT_AUDIT_PASS rebuilt=1 retained=51 text_delta='+str(result['text_delta'])+' runtime=0')


if __name__ == '__main__':
    main()
