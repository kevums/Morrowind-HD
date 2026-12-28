"""Reproduce and rebuild the retained world placement consumer."""
import copy
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from relink_scene_heap_census_wp1313 import rule
from control_additive_fog_units_wp1319 import ENGINE, RSX, PROBES, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from plan_first_person_native_build_wp1329 import recorded_dependencies
from prepare_exterior_heap_wp1434 import ROOT, BASE, BASE_SHA, AUDIT, OUT as SOURCE, BULLET, HEADER, digest
AUDIT_SHA=digest(AUDIT)

OUT = ROOT/'artifacts/diagnostics/wp1434-exterior-heap-native-objects-v1'
HOST = ROOT/'artifacts/diagnostics/wp1434-exterior-heap-host-v1/result.json'


def main():
    assert not OUT.exists()
    checked = {}
    def watch(path, expected=None):
        path = Path(path).resolve(strict=True); h = digest(path)
        assert expected is None or h == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == h, str(path)
        checked[str(path)] = h; return path
    def read(path, expected=None): return json.loads(watch(path, expected).read_bytes())
    base = read(BASE, BASE_SHA); audit = read(AUDIT, AUDIT_SHA)
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    for p, h in audit['checked_files_sha256'].items(): watch(p, h)
    manifest = read(SOURCE/'source-manifest.json')
    assert manifest['baseline_sha256'] == BASE_SHA
    watch(manifest['preparer'], manifest['preparer_sha256'])
    host = read(HOST)
    assert host['source_manifest_sha256'] == digest(SOURCE/'source-manifest.json')
    assert all(host[k] for k in ('host_tests_passed', 'asan_ubsan', 'scene_recovery_contract_passed', 'source_transform_matches'))
    for p, h in host['checked_files_sha256'].items(): watch(p, h)
    candidates = {row['destination']: watch(row['candidate'], row['candidate_sha256']) for row in manifest['files']}
    controls = {p: watch(row['path'], row['sha256']) for p, row in base['retained_root_controls'].items()}
    applied = {p: watch(row['path'], row['sha256']) for p, row in base['engine_applied_copies'].items()}
    for row in manifest['files']:
        watch(row['control'], row['control_sha256'])
        assert digest((controls | applied).get(row['destination'], row['original'])) == row['control_sha256']
    units = copy.deepcopy(base['units'])
    recorded = recorded_dependencies(ENGINE)
    for row in manifest['files']:
        if any(u['target']==row['target'] for u in units): continue
        target=row['target']; build=Path(row['build']); obj=build/target; data=recorded_dependencies(build)[target]
        assert data['valid']
        units.append(dict(build=str(build),target=target,archive=row['archive'],
            original_object=str(obj),original_sha256=digest(obj),candidate_object=str(obj),candidate_sha256=digest(obj),
            compile_command=rule(build,target),dependency_paths=sorted(data['paths'])))
    lookup = {(u['build'], u['target']): u for u in units}
    selected = {key for key, u in lookup.items() if set(candidates).intersection(u['dependency_paths'])}
    excluded = []
    for build in (ENGINE, RSX, BULLET/'build-ppu'):
        for name in ('build.ninja', '.ninja_deps', '.ninja_log'): watch(build/name)
        for target, data in recorded_dependencies(build).items():
            if not set(candidates).intersection(data['paths']): continue
            assert data['valid'], target
            if build == RSX and target in PROBES: excluded.append(target); continue
            key = (str(build), target)
            assert key in lookup, 'Untracked linked consumer: '+str(key)
            selected.add(key)
    assert len(selected) == 1 and len(units) == 60
    assert {key[1] for key in selected} == {row['target'] for row in manifest['files']}
    old = {key: copy.deepcopy(lookup[key]) for key in selected}
    saved_root = {p: Path(p).read_bytes() for p in set(controls) | {p for p in candidates if p.startswith(str(ROOT))}}
    originals = {p: digest(p) for p in saved_root}
    for row in manifest['files']:
        for p in (row['destination'],str(Path(row['build'])/row['target'])): originals[p]=digest(p)
    OUT.mkdir(parents=True); watch(__file__)
    report = dict(work_package='WP-1434', baseline=str(BASE), baseline_sha256=BASE_SHA,
        source_manifest=str(SOURCE/'source-manifest.json'), source_manifest_sha256=digest(SOURCE/'source-manifest.json'),
        host_result=str(HOST), host_result_sha256=digest(HOST), units=units,
        selected_consumers=[list(k) for k in sorted(selected)], excluded_probe_targets=excluded,
        objects={}, original_consumers_reproduced=False, all_consumers_compiled=False,
        source_restored=False, inputs_unchanged=False, link_passed=False, changed_inputs=[],
        protected_original_sha256=originals,
        retained_root_controls={p: dict(path=str(s), sha256=digest(s)) for p, s in controls.items()},
        engine_applied_copies={p: dict(path=str(s), sha256=digest(s)) for p, s in applied.items()},
        kernel_only_fallback_minimum=4194304, heap_credit_maximum=4194304, probe_allocations=False, runtime_tested=False, hardware_freeze_resolved=False)
    def save(): (OUT/'compiler-result.json').write_text(json.dumps(report, indent=2)+'\n')
    transaction = None
    try:
        with EngineSourceTransaction(base['source_identity']) as transaction:
            saved_engine = {p: Path(p).read_bytes() for p in set(applied) | set(candidates)}
            try:
                for p, source in applied.items(): shutil.copyfile(source, p)
                for p, source in controls.items():
                    if Path(p).resolve() != source.resolve(): shutil.copyfile(source, p)
                for role in ('control', 'candidate'):
                    if role == 'candidate':
                        for p, source in candidates.items(): shutil.copyfile(source, p)
                    for key in sorted(selected):
                        unit = lookup[key]; previous = old[key]
                        obj = OUT/role/Path(unit['target']).name; obj.parent.mkdir(exist_ok=True)
                        command = isolated_compile(previous['compile_command'], obj)
                        if role == 'candidate' and unit['build']==str(BULLET/'build-ppu'):
                            command[1:1]=['-I'+str(ROOT),'-D_GLIBCXX11_USE_C99_STDIO=1']
                        print('WP1434_COMPILE_BEGIN variant='+role+' unit='+obj.name, flush=True)
                        preflight = isolated_compile(command, Path(str(obj)+'.preflight'))
                        preflight[preflight.index('-c')] = '-M'
                        subprocess.run(preflight, cwd=unit['build'], env=sdk_environment(preflight), check=True)
                        deps = compiled_dependencies(Path(str(obj)+'.preflight'))
                        expected = set(previous['dependency_paths'])
                        if role == 'control': assert deps == expected, (sorted(deps-expected), sorted(expected-deps))
                        else:
                            assert expected <= deps, sorted(expected-deps)
                            assert any(p.endswith('/ExteriorStreamingPolicy.hpp') for p in deps)
                            assert all(Path(p).suffix in {'.h','.hpp','.tcc',''} for p in deps-expected)
                        hashes = {p: digest(p) for p in sorted(deps)}
                        if role == 'candidate':
                            before = report['objects'][unit['target']]['control']['dependency_sha256']
                            for p, h in hashes.items():
                                if p in before: assert h == (digest(candidates[p]) if p in candidates else before[p]), p
                                else: watch(controls.get(p,applied.get(p,p)),h)
                        subprocess.run(command, cwd=unit['build'], env=sdk_environment(command), check=True)
                        assert compiled_dependencies(obj) == deps and all(digest(p) == h for p, h in hashes.items())
                        if role == 'control': assert digest(obj) == previous['candidate_sha256'], 'Retained object mismatch'
                        data = dict(object=str(obj), sha256=digest(obj), compile_command=command,
                            dependency_sha256=hashes, dependency_file_sha256=digest(str(obj)+'.d'))
                        report['objects'].setdefault(unit['target'], {})[role] = data
                        if role == 'candidate':
                            unit.update(candidate_object=str(obj), candidate_sha256=data['sha256'], compile_command=command,
                                dependency_paths=sorted(deps), generated_dependencies_sha256=data['dependency_file_sha256'])
                        save()
                    if role == 'control': report['original_consumers_reproduced'] = True
                report['all_consumers_compiled'] = True
            finally:
                for p, data in saved_root.items(): Path(p).write_bytes(data)
                for p, data in saved_engine.items(): Path(p).write_bytes(data)
    except BaseException as error:
        report['error'] = repr(error); raise
    finally:
        for p, data in saved_root.items():
            if Path(p).read_bytes() != data: Path(p).write_bytes(data)
        report['source_restored'] = bool(transaction and transaction.restored) and all(digest(p) == h for p, h in originals.items())
        report['changed_inputs'] = [p for p, h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked; save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1434_COMPILE_PASS rebuilt=1 retained=59 control_exact=1 originals_restored=1', flush=True)


if __name__ == '__main__': main()
