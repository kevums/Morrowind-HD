"""Reproduce both retained map consumers before changing low-memory restoration."""
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from prepare_map_save_memory_wp1395 import ROOT, digest

SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1395-map-save-memory-nativepack-v1/candidate-identity.json'
BASE_SHA = 'c3883bd4851268e8a3c2d788aafb0c1cc1ab7b97d02babd532763721cc918724'
OUT = ROOT/'artifacts/diagnostics/wp1396-map-restore-control-v1'
TARGETS = ['apps/openmw/CMakeFiles/openmw-lib.dir/'+s+'.cpp.obj'
           for s in ('mwgui/mapwindow', 'mwrender/globalmap')]


def main():
    assert not OUT.exists()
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
    audit = read(ROOT/'reports/renderer/wp1395-map-save-memory-native-audit-v1.json',
        '68f198b716aebb901e7663e66c7bb1966aade6bb0be0dd64cd01cd260c3f782b')
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    units = [u for u in base['units'] if u['target'] in TARGETS]
    assert len(units) == 2
    controls = {p:watch(r['path'], r['sha256']) for p,r in base['retained_root_controls'].items()}
    identity = read(base['source_identity'], base['source_identity_sha256'])
    controls.update({str(SOURCE/p):watch(r['production'], r['production_sha256'])
        for p,r in identity['files'].items()})
    controls.update({p:watch(r['path'], r['sha256']) for p,r in base['engine_applied_copies'].items()})
    mapwindow = SOURCE/'apps/openmw/mwgui/mapwindow.cpp'
    watch(mapwindow, 'dd53e8474fc7967bcfd7b9ba0d98ff6967631e7db65195b4a5060695fa3c5ab5')
    for u in units:
        obj = watch(u['candidate_object'], u['candidate_sha256'])
        watch(str(obj)+'.d', u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(u['dependency_paths'])
        watch(u['compile_command'][0])
    deps = set().union(*(set(u['dependency_paths']) for u in units))
    applied = {p:s for p,s in controls.items() if p in deps}
    saved = {p:Path(p).read_bytes() for p in applied}
    protected = {p:digest(watch(p)) for p in applied}
    expected = {p:digest(watch(controls.get(p,p))) for p in sorted(deps)}
    for name in ('build.ninja', '.ninja_deps', '.ninja_log'):
        watch(ENGINE/name)
    watch(__file__)
    OUT.mkdir(parents=True)
    copies = {}
    for relative in ('apps/openmw/mwgui/mapwindow.cpp', 'apps/openmw/mwrender/globalmap.cpp'):
        src = controls.get(str(SOURCE/relative), SOURCE/relative)
        dest = OUT/'source'/relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        copies[relative] = dict(path=str(dest), sha256=digest(dest))
    report = dict(work_package='WP-1396', baseline=str(BASE), baseline_sha256=BASE_SHA,
        units=units, objects={}, retained_source_copies=copies,
        restored_dependency_sources={p:dict(path=str(s), sha256=digest(s)) for p,s in applied.items()},
        protected_original_sha256=protected, source_restored=False, inputs_unchanged=False,
        all_controls_reproduced=False, candidate_compiled=False, runtime_tested=False)
    def save():
        (OUT/'control-result.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    try:
        for p,s in applied.items():
            if Path(p) != s:
                shutil.copyfile(s,p)
        for u in units:
            obj = OUT/Path(u['target']).name
            command = isolated_compile(u['compile_command'], obj)
            hashes = {p:digest(p) for p in sorted(u['dependency_paths'])}
            assert all(h == expected[p] for p,h in hashes.items())
            print('WP1396_CONTROL_BEGIN unit='+obj.name, flush=True)
            subprocess.run(command, cwd=u['build'], env=sdk_environment(command), check=True)
            assert compiled_dependencies(obj) == set(hashes)
            assert digest(obj) == u['candidate_sha256'], 'Retained control mismatch: '+u['target']
            assert all(digest(p) == h for p,h in hashes.items())
            report['objects'][u['target']] = dict(object=str(obj), sha256=digest(obj),
                compile_command=command, dependency_sha256=hashes, dependency_file_sha256=digest(str(obj)+'.d'))
            save()
            print('WP1396_CONTROL_PASS unit='+obj.name, flush=True)
        report['all_controls_reproduced'] = True
    except BaseException as error:
        report['error'] = repr(error)
        raise
    finally:
        for p,raw in saved.items():
            Path(p).write_bytes(raw)
        report['source_restored'] = all(digest(p) == h for p,h in protected.items())
        report['changed_inputs'] = [p for p,h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1396_CONTROLS_VERIFIED count=2 restored=1', flush=True)


if __name__ == '__main__':
    main()
