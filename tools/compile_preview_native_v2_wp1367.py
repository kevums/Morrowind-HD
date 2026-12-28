#!/usr/bin/env python3
"""Rebuild previews while tracking temporary dependency identities separately from restored inputs."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, RSX, PROBES, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from plan_first_person_native_build_wp1329 import recorded_dependencies
from prepare_preview_native_wp1367 import ENGINE as SOURCE, BASE, BASE_SHA
from relink_scene_heap_census_wp1313 import rule
from verify_restoration_manifest_wp1316 import digest



def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--host-result',type=Path,required=True)
    parser.add_argument('--lifecycle-result',type=Path,required=True)
    parser.add_argument('--blend-result',type=Path,required=True)
    parser.add_argument('--draw-once-result',type=Path,required=True)
    parser.add_argument('--output-root',type=Path,required=True)
    parser.add_argument('--reuse-controls',type=Path)
    parser.add_argument('--reuse-candidates',type=Path)
    args=parser.parse_args()
    out=args.output_root.resolve()
    assert not out.exists()
    checked={}
    def watch(p,expected=None):
        p=Path(p).resolve(strict=True); h=digest(p)
        assert expected is None or h==expected,str(p)
        assert str(p) not in checked or checked[str(p)] == h, 'Conflicting input identity: '+str(p)
        checked[str(p)]=h; return p
    def read(p,expected=None): return json.loads(watch(p,expected).read_bytes())
    baseline=read(BASE,BASE_SHA)
    reuse=read(args.reuse_controls) if args.reuse_controls else None
    if reuse:
        assert reuse['baseline_sha256']==BASE_SHA and reuse['original_consumers_reproduced']
        assert reuse['source_restored'] and reuse['inputs_unchanged']
    reuse_candidates=read(args.reuse_candidates) if args.reuse_candidates else None
    if reuse_candidates:
        assert reuse_candidates['baseline_sha256']==BASE_SHA
        assert all(reuse_candidates[k] for k in ('original_consumers_reproduced',
            'all_consumers_compiled','source_restored','inputs_unchanged'))
    audit=read(ROOT/'reports/input/wp1366-native-audit-v1.json')
    assert audit['verification_passed'] and audit['native_identity_sha256']==BASE_SHA
    for p,h in audit['checked_files_sha256'].items(): watch(p,h)
    manifest=read(args.source_root/'source-manifest.json')
    assert manifest['work_package']=='WP-1367'
    watch(manifest['preparer'],manifest['preparer_sha256'])
    host=read(args.host_result)
    assert all(host[k] for k in ('actual_ui_bridge_compiled','asan_ubsan_passed',
        'candidate_borrowed_gpu_handle_received','uv_origin_and_cache_switch_verified'))
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    lifecycle=read(args.lifecycle_result)
    assert all(lifecycle[k] for k in ('real_osg_callbacks','asan_ubsan_passed',
        'frame_borrow_lifetime','pool_byte_and_slot_limits','expired_storage_fenced','packet_gl_origin_preserved'))
    for p,h in lifecycle['checked_files_sha256'].items(): watch(p,h)
    blend=read(args.blend_result)
    assert all(blend[k] for k in ('actual_extractor','asan_ubsan_passed','preview_separate_alpha_and_additive',
        'ordinary_world_blending_retained','inactive_foreign_and_invalid_blends_rejected'))
    for p,h in blend['checked_files_sha256'].items(): watch(p,h)
    draw_once=read(args.draw_once_result)
    assert all(draw_once[k] for k in ('exact_engine_callback','real_osg','asan_ubsan_passed',
        'static_preview_updates_stop','ordinary_redraw_resumes','failed_target_retries_bounded'))
    for p,h in draw_once['checked_files_sha256'].items(): watch(p,h)
    candidates={}
    for row in manifest['files']:
        for role in ('original','control','candidate'): watch(row[role],row[role+'_sha256'])
        relative=Path(row['relative'])
        target=(SOURCE if relative.parts[0]=='apps' else ROOT)/relative
        watch(target)
        candidates[str(target.resolve())]=Path(row['candidate'])
    for source,row in manifest['helpers'].items():
        watch(row['candidate'],row['sha256']); watch(source,row['sha256'])
    watch(__file__); watch(ROOT/'tools/prepare_preview_native_wp1367.py')
    watch(ROOT/'tools/prepare_preview_consumer_wp1367.py')

    units={(u['build'],u['target']):copy.deepcopy(u) for u in baseline['units']}
    selected=set(); excluded=[]
    for build in (ENGINE,RSX):
        watch(build/'build.ninja')
        for target,data in recorded_dependencies(build).items():
            if not set(candidates).intersection(data['paths']): continue
            assert data['valid'],target
            if build==RSX and target in PROBES:
                excluded.append(target); continue
            if build==RSX and target.startswith('platform/ps3/rsx/CMakeFiles/openmw_ps3_rsx_runtime.dir/'):
                archive=build/'platform/ps3/rsx/libopenmw_ps3_rsx_runtime.a'
            elif build==ENGINE and target.startswith('components/CMakeFiles/components.dir/'):
                archive=build/'components/libcomponents.a'
            elif build==ENGINE and target.startswith('apps/openmw/CMakeFiles/openmw.dir/'):
                archive=None
            elif build==ENGINE and target.startswith('apps/openmw/CMakeFiles/openmw-lib.dir/'):
                archive=build/'apps/openmw/libopenmw-lib.a'
            else: raise AssertionError('Unexpected consumer: '+str(build/target))
            key=(str(build),target); selected.add(key)
            if key not in units:
                obj=watch(build/target)
                command=rule(build,target)
                units[key]=dict(build=str(build),target=target,archive=str(archive) if archive else None,
                    original_object=str(obj),original_sha256=digest(obj),candidate_object=str(obj),
                    candidate_sha256=digest(obj),compile_command=command,dependency_paths=sorted(data['paths']))
    for key,unit in units.items():
        if set(candidates).intersection(unit['dependency_paths']): selected.add(key)
    names={Path(units[k]['target']).name for k in selected}
    assert {'characterpreview.cpp.obj','OsgMyGuiBridge.cpp.obj','OsgNativeWorldBridge.cpp.obj',
        'RsxRenderDevice.cpp.obj','RsxNativeWorldBackend.cpp.obj'} <= names, names
    print('WP1367_CONSUMERS count='+str(len(selected))+' names='+','.join(sorted(names)),flush=True)
    old_units=copy.deepcopy(units)
    for key in selected:
        u=units[key]; watch(u['candidate_object'],u['candidate_sha256']); watch(u['original_object'],u['original_sha256'])
    out.mkdir(parents=True)
    report=dict(work_package='WP-1367',baseline=str(BASE),baseline_sha256=BASE_SHA,
        source_manifest=str((args.source_root/'source-manifest.json').resolve()),source_manifest_sha256=digest(args.source_root/'source-manifest.json'),
        host_result=str(args.host_result.resolve()),host_result_sha256=digest(args.host_result),
        lifecycle_result=str(args.lifecycle_result.resolve()),lifecycle_result_sha256=digest(args.lifecycle_result),
        blend_result=str(args.blend_result.resolve()),blend_result_sha256=digest(args.blend_result),
        draw_once_result=str(args.draw_once_result.resolve()),draw_once_result_sha256=digest(args.draw_once_result),
        source_identity=baseline['source_identity'],source_identity_sha256=baseline['source_identity_sha256'],
        engine_applied_copies=copy.deepcopy(baseline['engine_applied_copies']),
        protected_original_sha256=copy.deepcopy(baseline['protected_original_sha256']),
        selected_consumers=[list(k) for k in sorted(selected)],excluded_probe_targets=excluded,objects={},
        original_consumers_reproduced=False,all_consumers_compiled=False,link_passed=False,
        inputs_unchanged=False,source_restored=False,production_baseline_promoted=False,hardware_package_promoted=False)
    def save():
        report['units']=list(units.values())
        (out/'compiler-result.json').write_text(json.dumps(report,indent=2)+'\n')
    # Recreate every prior platform/engine override before comparing controls.
    # Protected working sources retain the older baseline between builds.
    controls={str((ROOT/p).resolve()):watch(ROOT/'artifacts/diagnostics/wp1359-ui-capacity-source-v1/candidate'/p)
        for p in ('platform/ps3/osg/OsgMyGuiBridge.hpp','platform/ps3/rsx/RsxNativeWorldBackend.hpp')}
    for p,row in baseline['retained_root_controls'].items():
        controls[p]=watch(row['path'],row['sha256'])
    base_manifest=read(baseline['source_manifest'],baseline['source_manifest_sha256'])
    for row in base_manifest['files']:
        if row['relative'].startswith('platform/'):
            controls[str((ROOT/row['relative']).resolve())]=watch(row['candidate'],row['candidate_sha256'])
    for target,row in base_manifest['helpers'].items():
        controls[target]=watch(row['candidate'],row['sha256'])
    report['retained_root_controls']={p:dict(path=str(source),sha256=digest(source)) for p,source in controls.items()}
    saved_root={p:Path(p).read_bytes() for p in set(controls)|{p for p in candidates if Path(p).is_relative_to(ROOT)}}
    transaction=None
    try:
        with EngineSourceTransaction(baseline['source_identity']) as transaction:
            applied=baseline['engine_applied_copies']
            saved_engine={p:Path(p).read_bytes() for p in set(applied)|{p for p in candidates if Path(p).is_relative_to(SOURCE)}}
            try:
                for p,row in applied.items(): shutil.copyfile(watch(row['path'],row['sha256']),p)
                for p,source in controls.items(): shutil.copyfile(source,p)
                for variant in ('control','candidate'):
                    if variant=='candidate':
                        for p,source in candidates.items(): shutil.copyfile(source,p)
                    for key in sorted(selected):
                        unit=units[key]; old=old_units[key]
                        obj=out/variant/Path(unit['target']).name
                        obj.parent.mkdir(exist_ok=True)
                        command=isolated_compile(old['compile_command'],obj)
                        if variant=='candidate':
                            previous_source=Path(command[command.index('-c')+1])
                            for row in manifest['files']:
                                if str(previous_source.resolve()) not in candidates and previous_source == Path(row['original']):
                                    relative=Path(row['relative'])
                                    command[command.index('-c')+1]=str((SOURCE if relative.parts[0]=='apps' else ROOT)/relative)
                                    break
                        if variant=='candidate' and reuse_candidates and unit['target'] in reuse_candidates['objects']:
                            cached=copy.deepcopy(reuse_candidates['objects'][unit['target']]['candidate'])
                            dependencies=cached['dependency_sha256']
                            if all(Path(p).is_file() and digest(Path(p))==h for p,h in dependencies.items()):
                                watch(cached['object'],cached['sha256'])
                                watch(cached['object']+'.d',cached['dependency_file_sha256'])
                                assert compiled_dependencies(Path(cached['object']))==set(dependencies)
                                assert isolated_compile(cached['compile_command'],obj)==command
                                report['objects'].setdefault(unit['target'],{})[variant]=cached
                                unit.update(candidate_object=cached['object'],candidate_sha256=cached['sha256'],
                                    compile_command=cached['compile_command'],dependency_paths=sorted(dependencies),
                                    generated_dependencies_sha256=cached['dependency_file_sha256'])
                                print('WP1367_CANDIDATE_REUSED unit='+obj.name,flush=True)
                                save()
                                continue
                        if variant=='control' and reuse and unit['target'] in reuse['objects']:
                            cached=copy.deepcopy(reuse['objects'][unit['target']]['control'])
                            watch(cached['object'],old['candidate_sha256'])
                            watch(cached['object']+'.d',cached['dependency_file_sha256'])
                            assert compiled_dependencies(Path(cached['object']))==set(old['dependency_paths'])
                            assert cached['dependency_sha256']=={p:digest(Path(p)) for p in old['dependency_paths']}
                            assert isolated_compile(cached['compile_command'],obj)==command
                            report['objects'].setdefault(unit['target'],{})[variant]=cached
                            print('WP1367_CONTROL_REUSED unit='+obj.name,flush=True)
                            save()
                            continue
                        print('WP1367_COMPILE_BEGIN variant='+variant+' unit='+obj.name,flush=True)
                        subprocess.run(command,cwd=unit['build'],env=sdk_environment(command),check=True)
                        deps=compiled_dependencies(obj)
                        hashes={p:digest(Path(p)) for p in deps}
                        if variant=='control':
                            assert digest(obj)==old['candidate_sha256'],'Control failed: '+obj.name
                            assert deps==set(old['dependency_paths']),'Control dependencies changed: '+obj.name
                        else:
                            before=report['objects'][unit['target']]['control']['dependency_sha256']
                            for p,h in hashes.items():
                                if p in candidates: assert h==digest(candidates[p]),p
                                elif p in before: assert h==before[p],p
                                elif p in controls: watch(controls[p],h)
                                elif p in applied: watch(applied[p]['path'],h)
                                else: watch(p,h)
                        row=dict(object=str(obj),sha256=digest(obj),compile_command=command,
                            dependency_sha256=hashes,dependency_file_sha256=digest(Path(str(obj)+'.d')))
                        report['objects'].setdefault(unit['target'],{})[variant]=row
                        if variant=='candidate':
                            unit.update(candidate_object=str(obj),candidate_sha256=row['sha256'],compile_command=command,
                                dependency_paths=sorted(deps),generated_dependencies_sha256=row['dependency_file_sha256'])
                        save()
                    if variant=='control': report['original_consumers_reproduced']=True
                report['all_consumers_compiled']=True
            finally:
                for p,data in saved_root.items(): Path(p).write_bytes(data)
                for p,data in saved_engine.items(): Path(p).write_bytes(data)
        report['source_restored']=transaction.restored
        for p,source in candidates.items():
            if Path(p).is_relative_to(SOURCE):
                report['engine_applied_copies'][p]=dict(path=str(source),sha256=digest(source))
        verify(checked)
    except BaseException as error:
        report['error']=str(error)
        raise
    finally:
        if transaction is not None: report['source_restored']=transaction.restored
        for p,data in saved_root.items():
            if Path(p).read_bytes()!=data: Path(p).write_bytes(data)
        report['changed_inputs']=[p for p,h in checked.items() if digest(Path(p))!=h]
        report['inputs_unchanged']=not report['changed_inputs']
        report['watched_input_sha256']=checked
        save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1367_NATIVE_COMPILE_PASS units='+str(len(selected))+' linked=0 inputs_restored=1',flush=True)


if __name__=='__main__': main()
