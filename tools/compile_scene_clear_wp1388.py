"""Reproduce the retained scene object, then compile only the full-cleanup change."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from prepare_scene_clear_wp1388 import ROOT, SOURCE, BASE, BASE_SHA, RELATIVE, TARGET, digest
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--host-result',type=Path,required=True)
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
    audit=read(ROOT/'reports/renderer/wp1386-tutorial-prompts-native-audit-v1.json',
               '754ca6a1998b93421f3cc2e7255a4f6e43ab91329e4c21418b59691881e73861')
    assert audit['verification_passed'] and audit['native_identity_sha256']==BASE_SHA
    manifest_path=args.source_root.resolve()/'source-manifest.json'
    m=read(manifest_path); assert m['baseline_sha256']==BASE_SHA and m['relative']==RELATIVE
    for role in ('original','control','candidate','preparer','patch'): watch(m[role],m[role+'_sha256'])
    host=read(args.host_result)
    assert host['source_manifest_sha256']==digest(manifest_path)
    assert all(host[k] for k in ('host_tests_passed','actual_scene_clear_body','asan_ubsan_passed','desktop_unchanged'))
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    assert len(base['units'])==44
    unit=copy.deepcopy(next(u for u in base['units'] if u['target']==TARGET))
    old_object=watch(unit['candidate_object'],unit['candidate_sha256'])
    deps=set(unit['dependency_paths']); assert compiled_dependencies(old_object)==deps
    source=SOURCE/RELATIVE; assert str(source) in deps
    original=watch(unit['original_object'],unit['original_sha256'])
    archive=watch(unit['archive'],audit['checked_files_sha256'][unit['archive']])
    assert [h for name,h in archive_members(archive) if name==original.name]==[unit['original_sha256']]
    controls={p:watch(r['path'],r['sha256']) for p,r in base['retained_root_controls'].items()}
    identity=read(base['source_identity'],base['source_identity_sha256'])
    controls.update({str(SOURCE/p):watch(r['production'],r['production_sha256']) for p,r in identity['files'].items()})
    controls.update({p:watch(r['path'],r['sha256']) for p,r in base['engine_applied_copies'].items()})
    assert digest(controls[str(source)])==m['control_sha256']
    applied={p:s for p,s in controls.items() if p in deps}
    saved={p:Path(p).read_bytes() for p in applied}
    protected={p:digest(watch(p)) for p in saved}
    dependencies={p:digest(watch(controls.get(p,p))) for p in sorted(deps)}
    command=rule(ENGINE,TARGET)
    assert isolated_compile(command,old_object)==unit['compile_command']
    for name in ('build.ninja','.ninja_deps','.ninja_log'): watch(ENGINE/name)
    watch(__file__)
    units=copy.deepcopy(base['units']); units[units.index(next(u for u in units if u['target']==TARGET))]=unit
    out.mkdir(parents=True)
    report=dict(work_package='WP-1388',baseline=str(BASE),baseline_sha256=BASE_SHA,
        source_manifest=str(manifest_path),source_manifest_sha256=digest(manifest_path),
        host_result=str(args.host_result.resolve()),host_result_sha256=digest(args.host_result),
        units=units,selected_consumers=[[str(ENGINE),TARGET]],objects={},
        original_consumers_reproduced=False,all_consumers_compiled=False,source_restored=False,
        inputs_unchanged=False,changed_inputs=[],protected_original_sha256=protected,
        restored_dependency_sources={p:dict(path=str(s),sha256=digest(s)) for p,s in applied.items()},
        control_shipped_object_sha256=digest(old_object),control_archive_member_sha256=digest(original),
        rebuilt_game_objects=1,retained_game_objects=43,link_passed=False,runtime_tested=False,
        hardware_freeze_resolved=False,production_baseline_promoted=False,hardware_package_promoted=False)
    def save(): (out/'compiler-result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    try:
        for p,s in applied.items(): shutil.copyfile(s,p)
        for role in ('control','candidate'):
            shutil.copyfile(m[role],source)
            obj=out/role/original.name; obj.parent.mkdir()
            compile_command=isolated_compile(command,obj)
            print('WP1388_COMPILE_BEGIN variant='+role,flush=True)
            subprocess.run(compile_command,cwd=ENGINE,env=sdk_environment(compile_command),check=True)
            assert compiled_dependencies(obj)==deps
            hashes={p:digest(p) for p in sorted(deps)}
            for p,h in dependencies.items(): assert hashes[p]==(m[role+'_sha256'] if p==str(source) else h),p
            report['objects'].setdefault(TARGET,{})[role]=dict(object=str(obj),sha256=digest(obj),
                compile_command=compile_command,dependency_sha256=hashes,dependency_file_sha256=digest(str(obj)+'.d'))
            if role=='control':
                assert digest(obj)==digest(old_object),'Retained scene consumer does not reproduce'
                report['original_consumers_reproduced']=True
            else:
                assert digest(obj)!=digest(old_object)
                unit.update(candidate_object=str(obj),candidate_sha256=digest(obj),compile_command=compile_command,
                            generated_dependencies_sha256=digest(str(obj)+'.d'))
                report['all_consumers_compiled']=True
            save(); print('WP1388_COMPILE_PASS variant='+role,flush=True)
    except BaseException as error:
        report['error']=repr(error); raise
    finally:
        for p,raw in saved.items(): Path(p).write_bytes(raw)
        report['source_restored']=all(digest(p)==h for p,h in protected.items())
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs']
        report['watched_input_sha256']=checked; save()
    assert report['inputs_unchanged'] and report['source_restored']


if __name__=='__main__': main()
