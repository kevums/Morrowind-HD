#!/usr/bin/env python3
"""Reproduce the current render-leaf object and compile the per-leaf uniform candidate."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, RSX, PROBES, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from plan_first_person_native_build_wp1329 import recorded_dependencies
from control_additive_fog_units_wp1319 import ROOT
from verify_restoration_manifest_wp1316 import digest
BASE = ROOT/'artifacts/diagnostics/wp1406-ui-reuse-current-nativepack-v1/candidate-identity.json'
BASE_SHA = 'a7851f442701c94d0b25399cbfc9a4aa470179b291c13a8aee61eeb071742e90'
AUDIT = ROOT/'reports/renderer/wp1406-ui-reuse-current-native-audit-v1.json'
AUDIT_SHA = '3041f63db804ef59ce156f6a36d52d7decf211d2114301a8631c2228d6f1d9eb'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--host-result',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    out=args.output.resolve(); assert not out.exists()
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True); h=digest(path)
        assert expected is None or h==expected,str(path)
        assert str(path) not in checked or checked[str(path)]==h,str(path)
        checked[str(path)]=h; return path
    def read(path,expected=None): return json.loads(watch(path,expected).read_bytes())
    base=read(BASE,BASE_SHA)
    audit=read(AUDIT,AUDIT_SHA)
    assert audit['verification_passed'] and audit['native_identity_sha256']==BASE_SHA
    for path,h in audit['checked_files_sha256'].items(): watch(path,h)
    manifest=read(args.source_root/'source-manifest.json')
    assert manifest['work_package']=='WP-1408' and manifest['baseline_sha256']==BASE_SHA
    watch(manifest['preparer'],manifest['preparer_sha256'])
    host=read(args.host_result)
    assert host['source_manifest_sha256']==digest(args.source_root/'source-manifest.json')
    assert all(host[k] for k in ('actual_resolver_and_batch','exhaustive_semantics_passed','allocation_free',
        'source_scope_verified','asan_ubsan_passed'))
    for path,h in host['checked_files_sha256'].items(): watch(path,h)
    candidates={}
    for row in manifest['files']:
        watch(row['control'],row['control_sha256'])
        candidates[str((ROOT/row['relative']).resolve())]=watch(row['candidate'],row['candidate_sha256'])
    controls={p:watch(r['path'],r['sha256']) for p,r in base['retained_root_controls'].items()}
    prior=read(base['source_manifest'],base['source_manifest_sha256'])
    for row in prior['files']:
        controls[str((ROOT/row['relative']).resolve())]=watch(row['candidate'],row['candidate_sha256'])
    for row in manifest['files']:
        assert digest(controls[str((ROOT/row['relative']).resolve())])==row['control_sha256']
    units=copy.deepcopy(base['units'])
    lookup={(u['build'],u['target']):u for u in units}
    selected={key for key,u in lookup.items() if set(candidates).intersection(u['dependency_paths'])}
    excluded=[]
    for build in (ENGINE,RSX):
        for name in ('build.ninja','.ninja_deps','.ninja_log'): watch(build/name)
        for target,data in recorded_dependencies(build).items():
            if not set(candidates).intersection(data['paths']): continue
            assert data['valid'],target
            if build==RSX and target in PROBES: excluded.append(target); continue
            key=(str(build),target)
            assert key in lookup,'Untracked linked consumer: '+str(key)
            selected.add(key)
    assert len(selected)==1 and len(units)==45,selected
    old={key:copy.deepcopy(lookup[key]) for key in selected}
    out.mkdir(parents=True)
    saved_root={p:Path(p).read_bytes() for p in set(controls)|set(candidates)}
    originals={p:digest(p) for p in saved_root}
    watch(__file__)
    report=dict(work_package='WP-1408',baseline=str(BASE),baseline_sha256=BASE_SHA,
        source_manifest=str((args.source_root/'source-manifest.json').resolve()),
        source_manifest_sha256=digest(args.source_root/'source-manifest.json'),
        host_result=str(args.host_result.resolve()),host_result_sha256=digest(args.host_result),
        units=units,selected_consumers=[list(k) for k in sorted(selected)],excluded_probe_targets=excluded,
        objects={},original_consumers_reproduced=False,all_consumers_compiled=False,
        source_restored=False,inputs_unchanged=False,link_passed=False,changed_inputs=[],
        protected_original_sha256=originals,
        retained_root_controls={p:dict(path=str(s),sha256=digest(s)) for p,s in controls.items()},
        hardware_freeze_resolved=False,production_baseline_promoted=False,hardware_package_promoted=False)
    def save(): (out/'compiler-result.json').write_text(json.dumps(report,indent=2)+'\n')
    transaction=None
    try:
        with EngineSourceTransaction(base['source_identity']) as transaction:
            applied=base['engine_applied_copies']
            saved_engine={p:Path(p).read_bytes() for p in applied}
            try:
                for p,row in applied.items(): shutil.copyfile(watch(row['path'],row['sha256']),p)
                for p,source in controls.items():
                    if Path(p).resolve()!=source.resolve(): shutil.copyfile(source,p)
                for variant in ('control','candidate'):
                    if variant=='candidate':
                        for p,source in candidates.items(): shutil.copyfile(source,p)
                    for key in sorted(selected):
                        unit=lookup[key]; previous=old[key]
                        obj=out/variant/Path(unit['target']).name; obj.parent.mkdir(exist_ok=True)
                        command=isolated_compile(previous['compile_command'],obj)
                        print('WP1408_COMPILE_BEGIN variant='+variant+' unit='+obj.name,flush=True)
                        preflight=isolated_compile(command,Path(str(obj)+'.preflight'))
                        preflight[preflight.index('-c')]='-M'
                        subprocess.run(preflight,cwd=unit['build'],env=sdk_environment(preflight),check=True)
                        assert compiled_dependencies(Path(str(obj)+'.preflight'))==set(previous['dependency_paths'])
                        prehashes={p:digest(p) for p in previous['dependency_paths']}
                        subprocess.run(command,cwd=unit['build'],env=sdk_environment(command),check=True)
                        assert all(digest(p)==h for p,h in prehashes.items())
                        deps=compiled_dependencies(obj)
                        assert deps==set(previous['dependency_paths']),'Dependencies changed: '+obj.name
                        hashes={p:digest(p) for p in deps}
                        if variant=='control': assert digest(obj)==previous['candidate_sha256'],'Control mismatch: '+obj.name
                        else:
                            before=report['objects'][unit['target']]['control']['dependency_sha256']
                            for p,h in hashes.items():
                                assert h==(digest(candidates[p]) if p in candidates else before[p]),p
                        data=dict(object=str(obj),sha256=digest(obj),compile_command=command,
                            dependency_sha256=hashes,dependency_file_sha256=digest(str(obj)+'.d'))
                        report['objects'].setdefault(unit['target'],{})[variant]=data
                        if variant=='candidate':
                            unit.update(candidate_object=str(obj),candidate_sha256=data['sha256'],compile_command=command,
                                dependency_paths=sorted(deps),generated_dependencies_sha256=data['dependency_file_sha256'])
                        save()
                    if variant=='control': report['original_consumers_reproduced']=True
                report['all_consumers_compiled']=True
            finally:
                for p,data in saved_root.items(): Path(p).write_bytes(data)
                for p,data in saved_engine.items(): Path(p).write_bytes(data)
    except BaseException as error:
        report['error']=repr(error); raise
    finally:
        for p,data in saved_root.items():
            if Path(p).read_bytes()!=data: Path(p).write_bytes(data)
        report['source_restored']=bool(transaction and transaction.restored) and all(digest(p)==h for p,h in originals.items())
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs']
        report['watched_input_sha256']=checked; save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1408_COMPILE_PASS rebuilt=1 retained=44 controls_exact=1 originals_restored=1',flush=True)


if __name__=='__main__': main()
