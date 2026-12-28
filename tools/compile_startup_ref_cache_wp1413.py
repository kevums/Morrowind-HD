"""Compile bounded cell-load diagnostics with its exact retained control."""
import copy
import json
from pathlib import Path
import shutil
import subprocess

from check_map_save_memory_wp1395 import local_path
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from prepare_startup_ref_cache_wp1413 import BASE, BASE_SHA, SOURCE, TARGETS
from prepare_map_save_memory_wp1395 import ROOT, digest

OUT = ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-native-objects-v1'


def main():
    assert not OUT.exists()
    checked={}
    def watch(p,expected=None):
        p=local_path(str(p)).resolve(strict=True); h=digest(p)
        assert expected is None or h==expected,str(p)
        assert str(p) not in checked or checked[str(p)]==h,str(p)
        checked[str(p)]=h
        return p
    def read(p,expected=None): return json.loads(watch(p,expected).read_bytes())
    base=read(BASE,BASE_SHA)
    manifest_path=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-source-v1/source-manifest.json'
    m=read(manifest_path)
    assert m['baseline_sha256']==BASE_SHA
    control_path=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-control-v1/control-result.json'
    control=read(control_path)
    assert all(control[k] for k in ('all_controls_reproduced','source_restored','inputs_unchanged'))
    for p,h in control['watched_input_sha256'].items(): watch(p,h)
    host_path=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-host-v1/result.json'
    host=read(host_path)
    assert host['source_manifest_sha256']==digest(manifest_path)
    assert all(host[k] for k in ('host_tests_passed','asan_ubsan','cache_contract_tested',
        'fallback_lookup_preserved','bounded_startup_cache','class_layout_unchanged','desktop_preprocessed_tokens_unchanged'))
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    helper=watch(m['helper'],m['helper_sha256'])
    watch(m['retained_helper'],m['helper_sha256'])
    units=copy.deepcopy(base['units'])
    assert len(units)==46
    added=[u for u in control['units'] if u['target'] not in {x['target'] for x in units}]
    assert len(added)==2 and {u['target'] for u in added}==set(TARGETS[1:])
    units.extend(copy.deepcopy(added))
    selected=[u for u in units if u['target'] in TARGETS]
    assert len(selected)==3
    applied={p:watch(r['path'],r['sha256']) for p,r in control['restored_dependency_sources'].items()}
    candidates={}
    for row in m['files']:
        p=str((SOURCE if row['relative'].startswith(('apps/','components/')) else ROOT)/row['relative'])
        applied[p]=watch(row['control'],row['control_sha256'])
        candidates[p]=watch(row['candidate'],row['candidate_sha256'])
    saved={p:Path(p).read_bytes() for p in applied}
    protected={p:digest(watch(p)) for p in saved}
    watch(__file__)
    OUT.mkdir(parents=True)
    report=dict(work_package='WP-1413',baseline=str(BASE),baseline_sha256=BASE_SHA,
        source_manifest=str(manifest_path),source_manifest_sha256=digest(manifest_path),
        host_result=str(host_path),host_result_sha256=digest(host_path),
        control_result=str(control_path),control_result_sha256=digest(control_path),
        units=units,objects={},selected_consumers=[[u['build'],u['target']] for u in selected],
        restored_dependency_sources={p:dict(path=str(s),sha256=digest(s)) for p,s in applied.items()},
        protected_original_sha256=protected,original_consumers_reproduced=True,all_consumers_compiled=False,
        source_restored=False,inputs_unchanged=False,changed_inputs=[],rebuilt_game_objects=3,retained_game_objects=45,
        link_passed=False,runtime_tested=False,hardware_freeze_resolved=False,
        production_baseline_promoted=False,hardware_package_promoted=False)
    def save(): (OUT/'compiler-result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    try:
        for p,s in applied.items():
            if Path(p)!=s: shutil.copyfile(s,p)
        for u in selected:
            previous=control['objects'][u['target']]
            watch(previous['object'],u['candidate_sha256'])
            watch(previous['object']+'.d',previous['dependency_file_sha256'])
            assert compiled_dependencies(Path(previous['object']))==set(u['dependency_paths'])
            assert all(digest(p)==h for p,h in previous['dependency_sha256'].items())
            report['objects'][u['target']]={'control':copy.deepcopy(previous)}
        for p,s in candidates.items(): shutil.copyfile(s,p)
        for u in selected:
            obj=OUT/'candidate'/Path(u['target']).name
            obj.parent.mkdir(exist_ok=True)
            command=isolated_compile(u['compile_command'],obj)
            preflight=isolated_compile(command,Path(str(obj)+'.preflight'))
            preflight[preflight.index('-c')]='-M'
            print('WP1413_CANDIDATE_BEGIN unit='+obj.name,flush=True)
            subprocess.run(preflight,cwd=u['build'],env=sdk_environment(preflight),check=True)
            deps=compiled_dependencies(Path(str(obj)+'.preflight'))
            previous=control['objects'][u['target']]['dependency_sha256']
            assert set(previous)<=deps, 'No retained dependency may disappear'
            assert str(helper) in deps
            hashes={p:digest(p) for p in sorted(deps)}
            for p,h in hashes.items():
                if p in candidates: assert h==digest(candidates[p]),p
                elif p in previous: assert h==previous[p],p
                else:
                    assert p==str(helper) or p.startswith('/home/kevums/.local/ps3dev-'),p
                    watch(p,h)
            subprocess.run(command,cwd=u['build'],env=sdk_environment(command),check=True)
            assert compiled_dependencies(obj)==deps and all(digest(p)==h for p,h in hashes.items())
            assert digest(obj)!=u['candidate_sha256']
            data=dict(object=str(obj),sha256=digest(obj),compile_command=command,dependency_sha256=hashes,
                dependency_file_sha256=digest(str(obj)+'.d'),
                preflight_dependency_file_sha256=digest(str(obj)+'.preflight.d'),
                added_dependencies=sorted(deps-set(previous)),removed_dependencies=sorted(set(previous)-deps))
            report['objects'][u['target']]['candidate']=data
            u.update(candidate_object=str(obj),candidate_sha256=digest(obj),compile_command=command,
                dependency_paths=sorted(deps),generated_dependencies_sha256=data['dependency_file_sha256'])
            save()
            print('WP1413_CANDIDATE_PASS unit='+obj.name,flush=True)
        report['all_consumers_compiled']=True
    except BaseException as error:
        report['error']=repr(error)
        raise
    finally:
        for p,raw in saved.items(): Path(p).write_bytes(raw)
        report['source_restored']=all(digest(p)==h for p,h in protected.items())
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs']
        report['watched_input_sha256']=checked
        save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1413_NATIVE_OBJECTS_PASS consumers=3 restored=1',flush=True)


if __name__=='__main__': main()
