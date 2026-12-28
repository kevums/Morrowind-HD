"""Reproduce six retained consumers, then compile the rebased preview candidate."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, RSX, PROBES, isolated_compile, sdk_environment
from inspect_save_preview_build_wp1392 import ROOT, SOURCE, BASE, BASE_SHA, ENGINE_TARGETS, inspect
from prepare_save_preview_native_wp1392 import digest
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); out=args.output.resolve(); assert not out.exists()
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True); h=digest(path)
        assert expected is None or h==expected,str(path)
        assert str(path) not in checked or checked[str(path)]==h,str(path)
        checked[str(path)]=h; return path
    def read(path,expected=None): return json.loads(watch(path,expected).read_bytes())
    base=read(BASE,BASE_SHA)
    audit=read(ROOT/'reports/renderer/wp1388-scene-clear-native-audit-v1.json',
        '6af9017a50faf5bd92fe7c08c49aa081e396de2db448ae2a288e8bdc74e57b1c')
    assert audit['verification_passed'] and audit['native_identity_sha256']==BASE_SHA
    manifest_path=ROOT/'artifacts/diagnostics/wp1392-save-preview-source-v2/source-manifest.json'
    m=read(manifest_path); assert m['baseline_sha256']==BASE_SHA and m['retained_rsx_header_restored']
    for role in ('preparer','patch','engine_patch'): watch(m[role],m[role+'_sha256'])
    host=read(m['host_result'],m['host_result_sha256'])
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    assert m['actual_host_tested_bodies_unchanged']
    assert all(host[k] for k in ('helper_tests_passed','asan_ubsan_passed',
        'actual_capture_body_tested','actual_dialog_body_tested','native_headers_compiled'))
    _,records,consumers=inspect()
    excluded=[r['target'] for r in consumers if r['build']==str(RSX) and r['target'] in PROBES]
    selected={(r['build'],r['target']) for r in consumers if r['target'] not in excluded}
    selected.update((str(ENGINE),t) for t in ENGINE_TARGETS)
    assert len(selected)==6 and set(excluded)==PROBES and all(r['valid'] for r in consumers)
    units=copy.deepcopy(base['units']); assert len(units)==44
    target=ENGINE_TARGETS[1]; original=watch(ENGINE/target)
    archive=watch(ENGINE/'apps/openmw/libopenmw-lib.a',
        audit['checked_files_sha256'][str(ENGINE/'apps/openmw/libopenmw-lib.a')])
    assert [h for name,h in archive_members(archive) if name==original.name]==[digest(original)]
    assert original.name not in next(a for a in base['archives'] if a['original']==str(archive))['replaced_members']
    assert not any(u['target']==target for u in units) and records[str(ENGINE)][target]['valid']
    units.append(dict(build=str(ENGINE),target=target,archive=str(archive),original_object=str(original),
        original_sha256=digest(original),candidate_object=str(original),candidate_sha256=digest(original),
        compile_command=rule(ENGINE,target),dependency_paths=sorted(records[str(ENGINE)][target]['paths'])))
    selected_units=[u for u in units if (u['build'],u['target']) in selected]
    assert len(selected_units)==6
    old={u['target']:copy.deepcopy(u) for u in selected_units}
    for u in selected_units:
        obj=watch(u['candidate_object'],u['candidate_sha256'])
        if u['target']!=target:
            watch(str(obj)+'.d',u['generated_dependencies_sha256'])
            assert compiled_dependencies(obj)==set(u['dependency_paths'])
        watch(u['compile_command'][0])
    controls={p:watch(r['path'],r['sha256']) for p,r in base['retained_root_controls'].items()}
    identity=read(base['source_identity'],base['source_identity_sha256'])
    controls.update({str(SOURCE/p):watch(r['production'],r['production_sha256']) for p,r in identity['files'].items()})
    controls.update({p:watch(r['path'],r['sha256']) for p,r in base['engine_applied_copies'].items()})
    candidates={}
    for row in m['files']:
        p=str((ROOT if row['relative'].startswith('platform/') else SOURCE)/row['relative'])
        source=watch(row['control'],row['control_sha256'])
        assert digest(controls.get(p,p))==row['control_sha256'],p
        controls[p]=source; candidates[p]=watch(row['candidate'],row['candidate_sha256'])
    deps=set().union(*(set(u['dependency_paths']) for u in selected_units))
    applied={p:s for p,s in controls.items() if p in deps}
    assert set(candidates)<=applied.keys()
    saved={p:Path(p).read_bytes() for p in applied}
    protected={p:digest(watch(p)) for p in saved}
    dependencies={p:digest(watch(controls.get(p,p))) for p in sorted(deps)}
    helpers={str(ROOT/p) for p in ('platform/ps3/renderer/SavePreview.hpp',
        'platform/ps3/renderer/SavePreviewMemory.hpp','platform/ps3/osg/SavePreviewJpeg.hpp')}
    for p in helpers: watch(p,host['checked_files_sha256'][p])
    for build in (ENGINE,RSX):
        for name in ('build.ninja','.ninja_deps','.ninja_log'): watch(build/name)
    watch(__file__); watch(ROOT/'tools/inspect_save_preview_build_wp1392.py')
    out.mkdir(parents=True)
    report=dict(work_package='WP-1392',baseline=str(BASE),baseline_sha256=BASE_SHA,
        source_manifest=str(manifest_path),source_manifest_sha256=digest(manifest_path),
        host_result=m['host_result'],host_result_sha256=m['host_result_sha256'],units=units,
        selected_consumers=sorted(selected),header_consumers=consumers,excluded_probe_targets=sorted(excluded),
        objects={},original_consumers_reproduced=False,all_consumers_compiled=False,
        source_restored=False,inputs_unchanged=False,changed_inputs=[],protected_original_sha256=protected,
        restored_dependency_sources={p:dict(path=str(s),sha256=digest(s)) for p,s in applied.items()},
        rebuilt_game_objects=6,retained_game_objects=39,link_passed=False,runtime_tested=False,
        hardware_freeze_resolved=False,production_baseline_promoted=False,hardware_package_promoted=False)
    def save(): (out/'compiler-result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    try:
        for p,s in applied.items():
            if Path(p)!=s: shutil.copyfile(s,p)
        for role in ('control','candidate'):
            if role=='candidate':
                for p,s in candidates.items(): shutil.copyfile(s,p)
            for u in selected_units:
                previous=old[u['target']]; obj=out/role/Path(u['target']).name
                obj.parent.mkdir(exist_ok=True)
                command=isolated_compile(previous['compile_command'],obj)
                print('WP1392_COMPILE_BEGIN variant='+role+' unit='+obj.name,flush=True)
                # Freeze the actual candidate include closure before code generation.
                preflight=isolated_compile(command,Path(str(obj)+'.preflight'))
                preflight[preflight.index('-c')]='-M'
                subprocess.run(preflight,cwd=u['build'],env=sdk_environment(preflight),check=True)
                expected_deps=compiled_dependencies(Path(str(obj)+'.preflight'))
                before=set(previous['dependency_paths'])
                if role=='control': assert expected_deps==before,(u['target'],expected_deps^before)
                hashes={p:digest(p) for p in sorted(expected_deps)}
                for p,h in hashes.items():
                    if p in dependencies:
                        assert h==(digest(candidates[p]) if role=='candidate' and p in candidates else dependencies[p]),p
                    else:
                        assert role=='candidate'
                        assert p in helpers or not p.startswith((str(ROOT)+'/',str(SOURCE)+'/')),p
                        watch(p,h)
                subprocess.run(command,cwd=u['build'],env=sdk_environment(command),check=True)
                assert compiled_dependencies(obj)==expected_deps
                assert all(digest(p)==h for p,h in hashes.items())
                data=dict(object=str(obj),sha256=digest(obj),compile_command=command,
                    dependency_sha256=hashes,dependency_file_sha256=digest(str(obj)+'.d'),
                    added_dependencies=sorted(expected_deps-before),removed_dependencies=sorted(before-expected_deps),
                    preflight_dependency_file_sha256=digest(str(obj)+'.preflight.d'))
                report['objects'].setdefault(u['target'],{})[role]=data
                if role=='control': assert digest(obj)==previous['candidate_sha256'],'Control does not reproduce: '+u['target']
                else:
                    u.update(candidate_object=str(obj),candidate_sha256=digest(obj),compile_command=command,
                        dependency_paths=sorted(expected_deps),generated_dependencies_sha256=data['dependency_file_sha256'])
                save(); print('WP1392_COMPILE_PASS variant='+role+' unit='+obj.name,flush=True)
            if role=='control': report['original_consumers_reproduced']=True
        report['all_consumers_compiled']=True
        report['changed_object_targets']=[t for t,p in report['objects'].items() if p['control']['sha256']!=p['candidate']['sha256']]
    except BaseException as error:
        report['error']=repr(error); raise
    finally:
        for p,raw in saved.items(): Path(p).write_bytes(raw)
        report['source_restored']=all(digest(p)==h for p,h in protected.items())
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs']; report['watched_input_sha256']=checked; save()
    assert report['inputs_unchanged'] and report['source_restored']
    print('WP1392_NATIVE_OBJECTS_PASS controls=6 candidates=6 sources_restored=1',flush=True)

if __name__=='__main__': main()
