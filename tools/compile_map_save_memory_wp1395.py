"""Reproduce retained GlobalMap and compile its PS3 save-memory correction."""
import copy
import json
from pathlib import Path
import shutil
import subprocess

from check_map_save_memory_wp1395 import local_path
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from prepare_map_save_memory_wp1395 import ROOT, BASE, BASE_SHA, RELATIVE, digest, transform
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members

SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
TARGET = 'apps/openmw/CMakeFiles/openmw-lib.dir/mwrender/globalmap.cpp.obj'
OUT = ROOT/'artifacts/diagnostics/wp1395-map-save-memory-native-objects-v1'
AUDIT = ROOT/'reports/renderer/wp1392-save-preview-native-audit-v1.json'
AUDIT_SHA = '680991b329c5d1b248e1ea011007972ea7c753d268bdfda5358c579561dcc398'
HOST = ROOT/'artifacts/diagnostics/wp1395-map-save-memory-host-v1/result.json'
HOST_SHA = 'a358d34a67a36750fd2e2f0126ff3f7c1101cb7a98b0537e01e04f548e333e8d'


def main():
    assert not OUT.exists()
    checked = {}

    def watch(path, expected=None):
        path = local_path(str(path)).resolve(strict=True)
        h = digest(path)
        assert expected is None or h == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == h, str(path)
        checked[str(path)] = h
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    audit = read(AUDIT, AUDIT_SHA)
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    manifest_path = ROOT/'artifacts/diagnostics/wp1395-map-save-memory-source-v1/source-manifest.json'
    m = read(manifest_path)
    assert m['baseline_sha256'] == BASE_SHA and len(m['files']) == 1
    row = m['files'][0]
    assert row['relative'] == RELATIVE
    for role in ('original', 'control', 'candidate'):
        watch(row[role], row[role+'_sha256'])
    for role in ('preparer', 'patch'):
        watch(m[role], m[role+'_sha256'])
    assert transform(local_path(row['control']).read_text()) == local_path(row['candidate']).read_text()
    host = read(HOST, HOST_SHA)
    assert all(host[k] for k in ('host_tests_passed', 'actual_save_method_bodies_tested',
        'asan_ubsan', 'real_osg_image_and_png', 'desktop_preprocessed_source_unchanged'))
    for p, h in host['checked_files_sha256'].items():
        watch(p, h)
    assert len(base['units']) == 45
    units = copy.deepcopy(base['units'])
    unit = next(u for u in units if u['target'] == TARGET)
    old_object = watch(unit['candidate_object'], unit['candidate_sha256'])
    watch(str(old_object)+'.d', unit['generated_dependencies_sha256'])
    deps = set(unit['dependency_paths'])
    assert compiled_dependencies(old_object) == deps
    source = SOURCE/RELATIVE
    assert str(source) in deps
    original = watch(unit['original_object'], unit['original_sha256'])
    archive = watch(unit['archive'], audit['checked_files_sha256'][unit['archive']])
    assert [h for name, h in archive_members(archive) if name == original.name] == [unit['original_sha256']]
    controls = {p: watch(r['path'], r['sha256']) for p, r in base['retained_root_controls'].items()}
    identity = read(base['source_identity'], base['source_identity_sha256'])
    controls.update({str(SOURCE/p): watch(r['production'], r['production_sha256'])
        for p, r in identity['files'].items()})
    controls.update({p: watch(r['path'], r['sha256']) for p, r in base['engine_applied_copies'].items()})
    assert digest(controls[str(source)]) == row['control_sha256']
    applied = {p: s for p, s in controls.items() if p in deps}
    saved = {p: Path(p).read_bytes() for p in applied}
    protected = {p: digest(watch(p)) for p in saved}
    dependencies = {p: digest(watch(controls.get(p, p))) for p in sorted(deps)}
    command = rule(ENGINE, TARGET)
    assert isolated_compile(command, old_object) == unit['compile_command']
    watch(command[0])
    for name in ('build.ninja', '.ninja_deps', '.ninja_log'):
        watch(ENGINE/name)
    for name in ('compile_map_save_memory_wp1395.py', 'check_map_save_memory_wp1395.py',
                 'control_additive_fog_units_wp1319.py', 'compile_native_world_unit_wp1317.py',
                 'relink_scene_heap_census_wp1313.py', 'reproduce_native_link_wp1316.py'):
        watch(ROOT/'tools'/name)
    OUT.mkdir(parents=True)
    report = dict(work_package='WP-1395', baseline=str(BASE), baseline_sha256=BASE_SHA,
        source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path),
        host_result=str(HOST), host_result_sha256=HOST_SHA, units=units,
        selected_consumers=[[str(ENGINE), TARGET]], objects={},
        original_consumers_reproduced=False, all_consumers_compiled=False,
        source_restored=False, inputs_unchanged=False, changed_inputs=[],
        protected_original_sha256=protected,
        restored_dependency_sources={p: dict(path=str(s), sha256=digest(s)) for p, s in applied.items()},
        control_shipped_object_sha256=digest(old_object), control_archive_member_sha256=digest(original),
        rebuilt_game_objects=1, retained_game_objects=44, link_passed=False, runtime_tested=False,
        low_memory_map_restore_fixed=False, hardware_freeze_resolved=False,
        production_baseline_promoted=False, hardware_package_promoted=False)

    def save():
        (OUT/'compiler-result.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())

    try:
        for p, s in applied.items():
            if Path(p) != s:
                shutil.copyfile(s, p)
        for role in ('control', 'candidate'):
            shutil.copyfile(local_path(row[role]), source)
            obj = OUT/role/original.name
            obj.parent.mkdir()
            compile_command = isolated_compile(command, obj)
            print('WP1395_COMPILE_BEGIN variant='+role, flush=True)
            before = {p: digest(p) for p in sorted(deps)}
            for p, h in dependencies.items():
                assert before[p] == (row[role+'_sha256'] if p == str(source) else h), p
            subprocess.run(compile_command, cwd=ENGINE, env=sdk_environment(compile_command), check=True)
            assert compiled_dependencies(obj) == deps
            assert all(digest(p) == h for p, h in before.items())
            report['objects'].setdefault(TARGET, {})[role] = dict(object=str(obj), sha256=digest(obj),
                compile_command=compile_command, dependency_sha256=before,
                dependency_file_sha256=digest(str(obj)+'.d'))
            if role == 'control':
                assert digest(obj) == digest(old_object), 'Retained GlobalMap consumer does not reproduce'
                report['original_consumers_reproduced'] = True
            else:
                assert digest(obj) != digest(old_object)
                unit.update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=compile_command,
                    generated_dependencies_sha256=digest(str(obj)+'.d'))
                report['all_consumers_compiled'] = True
            save()
            print('WP1395_COMPILE_PASS variant='+role, flush=True)
    except BaseException as error:
        report['error'] = repr(error)
        raise
    finally:
        for p, raw in saved.items():
            Path(p).write_bytes(raw)
        report['source_restored'] = all(digest(p) == h for p, h in protected.items())
        report['changed_inputs'] = [p for p, h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        save()
    assert report['inputs_unchanged'] and report['source_restored']
    print('WP1395_NATIVE_OBJECTS_PASS controls=1 candidates=1 sources_restored=1', flush=True)


if __name__ == '__main__':
    main()
