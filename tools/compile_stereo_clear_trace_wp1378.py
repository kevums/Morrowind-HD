#!/usr/bin/env python3
"""Reproduce three renderer controls and compile bounded clear tracing over v2.45."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import isolated_compile,sdk_environment
from prepare_stereo_clear_trace_wp1378 import BASE,BASE_SHA,ROOT,HEADER,digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--host-result',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();assert not out.exists()
    checked={}
    def watch(p,expected=None):
        p=Path(p).resolve(strict=True);h=digest(p)
        assert expected is None or h==expected,str(p)
        assert str(p) not in checked or checked[str(p)]==h,str(p)
        checked[str(p)]=h;return p
    def read(p,expected=None):return json.loads(watch(p,expected).read_bytes())
    base=read(BASE,BASE_SHA)
    audit=read(ROOT/'reports/renderer/wp1375-new-game-native-audit-v1.json')
    assert audit['verification_passed'] and audit['native_identity_sha256']==BASE_SHA
    for p,h in audit['checked_files_sha256'].items():watch(p,h)
    manifest=read(args.source_root/'source-manifest.json')
    assert manifest['work_package']=='WP-1378' and manifest['baseline_sha256']==BASE_SHA
    watch(manifest['preparer'],manifest['preparer_sha256'])
    host=read(args.host_result)
    assert host['source_manifest_sha256']==digest(args.source_root/'source-manifest.json')
    for key in ('source_reconstruction_passed','asan_ubsan_passed','rsx_commands_forwarded',
        'shared_state_across_translation_units','trace_bounded','errno_preserved',
        'no_file_before_world_draws','failed_first_open_preserves_old_file',
        'failed_append_and_flush_stop_trace','context_changes_discard_old_raster'):
        assert host[key],key
    for p,h in host['checked_files_sha256'].items():watch(p,h)
    controls={p:watch(r['path'],r['sha256']) for p,r in base['retained_root_controls'].items()}
    candidates={}
    for row in manifest['files']:
        p=str(ROOT/row['relative'])
        controls[p]=watch(row['control'],row['control_sha256'])
        candidates[p]=watch(row['candidate'],row['candidate_sha256'])
    new_header=ROOT/HEADER;assert not new_header.exists()
    header=watch(manifest['new_header']['candidate'],manifest['new_header']['candidate_sha256'])
    assert manifest['new_header']['relative']==HEADER
    units=copy.deepcopy(base['units']);assert len(units)==41
    selected=[u for u in units if set(candidates).intersection(u['dependency_paths'])]
    assert len(selected)==3 and {Path(u['target']).name for u in selected}=={
        'LegacyGlRsxCommandSink.cpp.obj','RsxNativeWorldBackend.cpp.obj','RsxRenderDevice.cpp.obj'}
    deps=set().union(*(set(u['dependency_paths']) for u in selected))
    applied={p:s for p,s in controls.items() if p in deps}
    originals={p:Path(p).read_bytes() for p in applied}
    hashes={p:digest(p) for p in originals}
    for p,h in hashes.items():watch(p,h)
    old={u['target']:copy.deepcopy(u) for u in selected}
    watch(__file__);out.mkdir(parents=True)
    report=dict(work_package='WP-1378',baseline=str(BASE),baseline_sha256=BASE_SHA,
        source_manifest=str((args.source_root/'source-manifest.json').resolve()),
        source_manifest_sha256=digest(args.source_root/'source-manifest.json'),
        host_result=str(args.host_result.resolve()),host_result_sha256=digest(args.host_result),
        units=units,selected_consumers=[[u['build'],u['target']] for u in selected],objects={},
        original_consumers_reproduced=False,all_consumers_compiled=False,source_restored=False,
        inputs_unchanged=False,link_passed=False,changed_inputs=[],protected_original_sha256=hashes,
        new_header_originally_absent=True,new_header_removed=False,
        retained_root_controls={p:dict(path=str(s),sha256=digest(s)) for p,s in controls.items()},
        diagnostic_only=True,hardware_freeze_resolved=False,production_baseline_promoted=False,
        hardware_package_promoted=False)
    def save():(out/'compiler-result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    try:
        for p,s in applied.items():shutil.copyfile(s,p)
        for variant in ('control','candidate'):
            if variant=='candidate':
                for p,s in candidates.items():shutil.copyfile(s,p)
                shutil.copyfile(header,new_header)
            for unit in selected:
                previous=old[unit['target']]
                obj=out/variant/Path(unit['target']).name;obj.parent.mkdir(exist_ok=True)
                command=isolated_compile(previous['compile_command'],obj)
                print('WP1378_COMPILE_BEGIN variant='+variant+' unit='+obj.name,flush=True)
                subprocess.run(command,cwd=unit['build'],env=sdk_environment(command),check=True)
                dependencies=compiled_dependencies(obj)
                before=set(previous['dependency_paths'])
                if variant=='control':
                    assert dependencies==before and digest(obj)==previous['candidate_sha256'],obj.name
                else:
                    assert before<dependencies and str(new_header) in dependencies
                    assert all(not p.startswith(str(ROOT)+'/') or p==str(new_header)
                        for p in dependencies-before),'Unexpected new project dependency'
                    prior=report['objects'][unit['target']]['control']['dependency_sha256']
                    for p,h in prior.items():
                        assert digest(p)==(digest(candidates[p]) if p in candidates else h),p
                data=dict(object=str(obj),sha256=digest(obj),compile_command=command,
                    dependency_sha256={p:digest(p) for p in sorted(dependencies)},
                    dependency_file_sha256=digest(str(obj)+'.d'),added_dependencies=sorted(dependencies-before))
                report['objects'].setdefault(unit['target'],{})[variant]=data
                if variant=='candidate':
                    unit.update(candidate_object=str(obj),candidate_sha256=data['sha256'],compile_command=command,
                        dependency_paths=sorted(dependencies),generated_dependencies_sha256=data['dependency_file_sha256'])
                save()
            if variant=='control':report['original_consumers_reproduced']=True
        report['all_consumers_compiled']=True
    except BaseException as error:
        report['error']=repr(error);raise
    finally:
        for p,data in originals.items():Path(p).write_bytes(data)
        if new_header.exists():
            assert new_header==ROOT/'platform/ps3/rsx/StereoClearTrace.hpp' and not new_header.is_symlink()
            assert digest(new_header)==digest(header)
            new_header.unlink()
        report['new_header_removed']=not new_header.exists()
        report['source_restored']=report['new_header_removed'] and all(digest(p)==h for p,h in hashes.items())
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs'];report['watched_input_sha256']=checked;save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1378_COMPILE_PASS rebuilt=3 retained=38 controls_exact=1 source_restored=1',flush=True)


if __name__=='__main__':main()
