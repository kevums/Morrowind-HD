"""Independently audit the single rebuilt PPU unit and transactional restoration."""
import hashlib
import json
from pathlib import Path

from compile_native_world_unit_wp1317 import compiled_dependencies

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def digest(path, expected=None):
        path = Path(path).resolve(strict=True)
        if str(path) in checked:
            value = checked[str(path)]
            assert expected is None or value == expected, str(path)
            return value
        value = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return value

    def load(path, expected=None):
        digest(path, expected)
        return json.loads(Path(path).read_bytes())

    out = ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-native-objects-v2'
    report = load(out/'compiler-result.json')
    assert report['work_package'] == 'WP-1408'
    assert all(report[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled',
                                   'source_restored', 'inputs_unchanged'))
    assert not report['changed_inputs'] and not report['link_passed']
    for path, value in report['watched_input_sha256'].items(): digest(path, value)
    for path, value in report['protected_original_sha256'].items(): digest(path, value)
    base = load(report['baseline'], report['baseline_sha256'])
    assert report['baseline_sha256'] == 'a7851f442701c94d0b25399cbfc9a4aa470179b291c13a8aee61eeb071742e90'
    manifest = load(report['source_manifest'], report['source_manifest_sha256'])
    file, = manifest['files']
    assert file['relative'] == 'platform/ps3/osg/OsgRenderLeafBridge.cpp'
    for role in ('control', 'candidate'): digest(file[role], file[role+'_sha256'])
    host = load(report['host_result'], report['host_result_sha256'])
    assert all(host[k] for k in ('actual_resolver_and_batch', 'exhaustive_semantics_passed',
                                 'allocation_free', 'asan_ubsan_passed', 'source_scope_verified'))
    for path, value in host['checked_files_sha256'].items(): digest(path, value)
    build, target = report['selected_consumers'][0]
    assert len(report['selected_consumers']) == 1 and target.endswith('OsgRenderLeafBridge.cpp.obj')
    assert not report['excluded_probe_targets']
    old = {(u['build'], u['target']): u for u in base['units']}
    new = {(u['build'], u['target']): u for u in report['units']}
    assert len(old) == len(new) == 45 and old.keys() == new.keys()
    for key in old:
        digest(new[key]['candidate_object'], new[key]['candidate_sha256'])
        if key != (build, target): assert old[key] == new[key], key
    control, candidate = (report['objects'][target][role] for role in ('control', 'candidate'))
    assert control['sha256'] == old[(build, target)]['candidate_sha256']
    assert candidate['sha256'] == new[(build, target)]['candidate_sha256'] != control['sha256']
    changed = []
    for role, row in (('control', control), ('candidate', candidate)):
        digest(row['object'], row['sha256'])
        digest(row['object']+'.d', row['dependency_file_sha256'])
        assert compiled_dependencies(Path(row['object'])) == set(old[(build, target)]['dependency_paths'])
        assert set(row['dependency_sha256']) == set(old[(build, target)]['dependency_paths'])
    for path, value in control['dependency_sha256'].items():
        if value != candidate['dependency_sha256'][path]: changed.append(path)
    assert changed == [str(ROOT/file['relative'])], changed
    assert control['dependency_sha256'][changed[0]] == file['control_sha256']
    assert candidate['dependency_sha256'][changed[0]] == file['candidate_sha256']
    derivation = load(ROOT/'reports/input/wp1408-native-compile-derivation-v1.json')
    source = ROOT/derivation['source'].replace('\\', '/')
    output = ROOT/derivation['output'].replace('\\', '/')
    digest(source, derivation['source_sha256']); digest(output, derivation['output_sha256'])
    text = source.read_text()
    for change in derivation['changes']:
        assert text.count(change['old']) == change['count']
        text = text.replace(change['old'], change['new'])
    assert text.encode() == output.read_bytes()
    correction = load(ROOT/'reports/input/wp1408-native-compile-correction-v1.json')
    assert not correction['compile_started'] and not correction['source_transaction_started']
    failed = ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-native-objects-v1'
    assert failed.is_dir() and not list(failed.iterdir())
    source = ROOT/correction['source'].replace('\\', '/')
    output = ROOT/correction['output'].replace('\\', '/')
    digest(source, correction['source_sha256']); digest(output, correction['output_sha256'])
    text = source.read_text()
    for change in correction['changes']:
        assert text.count(change['old']) == change['count']
        text = text.replace(change['old'], change['new'])
    assert text.encode() == output.read_bytes()
    digest(__file__)
    destination = ROOT/'reports/renderer/wp1408-uniform-batch-native-review-v1.json'
    assert not destination.exists()
    destination.write_bytes((json.dumps(dict(work_package='WP-1408', verification_passed=True,
        rebuilt_units=1, retained_units=44, exact_control_reproduced=True, source_restored=True,
        dependency_paths_unchanged=True, changed_dependencies=changed,
        control_object_sha256=control['sha256'], candidate_object_sha256=candidate['sha256'],
        compiler_result_sha256=digest(out/'compiler-result.json'),
        linked=False, runtime_tested=False, hardware_fps_verified=False,
        checked_files_sha256=checked), indent=2)+'\n').encode())
    print('WP1408_NATIVE_REVIEW_PASS rebuilt=1 retained=44 control_exact=1 restoration=1 files='+str(len(checked)))


if __name__ == '__main__':
    main()
