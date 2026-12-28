"""Check all three query consumers, new dependencies and retained object identities."""
import json
import subprocess
from pathlib import Path
from prepare_exterior_recovery_wp1430 import ROOT,BASE,BASE_SHA,OUT as SOURCE,digest

def main():
    checked={}
    def watch(p,h=None):
        p=Path(p).resolve(strict=True); actual=digest(p)
        assert h is None or actual==h,str(p)
        checked[str(p)]=actual; return p
    def read(p,h=None): return json.loads(watch(p,h).read_bytes())
    base=read(BASE,BASE_SHA); source=read(SOURCE/'source-manifest.json')
    hp=ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-host-v1/result.json'; host=read(hp)
    assert host['host_tests_passed'] and host['asan_ubsan'] and host['scene_recovery_contract_passed']
    cp=ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-native-objects-v1/compiler-result.json'; compiled=read(cp)
    assert compiled['baseline_sha256']==BASE_SHA and compiled['source_manifest_sha256']==digest(SOURCE/'source-manifest.json')
    assert compiled['host_result_sha256']==digest(hp) and host['source_manifest_sha256']==compiled['source_manifest_sha256']
    assert all(compiled[k] for k in ('original_consumers_reproduced','all_consumers_compiled','source_restored','inputs_unchanged'))
    assert not compiled['changed_inputs'] and not compiled['link_passed']
    for report,key in ((host,'checked_files_sha256'),(compiled,'watched_input_sha256'),(compiled,'protected_original_sha256')):
        for p,h in report[key].items(): watch(p,h)
    before={u['target']:u for u in base['units']}; after={u['target']:u for u in compiled['units']}
    targets=set(compiled['objects']); assert len(targets)==1 and len(after)==60 and after.keys()==before.keys()|targets
    assert targets=={r['target'] for r in source['files']}
    assert all(after[k]==before[k] for k in before if k not in targets)
    changed=set(); added=set(); sizes={}
    for target,objects in compiled['objects'].items():
        for role in ('control','candidate'):
            row=objects[role]; watch(row['object'],row['sha256']); watch(row['object']+'.d',row['dependency_file_sha256'])
        assert objects['control']['sha256']==(before[target]['candidate_sha256'] if target in before else after[target]['original_sha256'])
        assert objects['candidate']['sha256']==after[target]['candidate_sha256']!=objects['control']['sha256']
        old,new=(objects[r]['dependency_sha256'] for r in ('control','candidate'))
        assert old.keys()<=new.keys()
        delta={p for p in old if new[p]!=old[p]}
        assert delta=={r['destination'] for r in source['files'] if r['target']==target}
        changed.update(delta); added.update(new.keys()-old.keys())
        size=watch(Path(objects['candidate']['compile_command'][0]).with_name('ppu-size'))
        sizes[target]=subprocess.check_output([str(size),objects['control']['object'],objects['candidate']['object']],text=True)
    for row in source['files']: watch(row['candidate'],row['candidate_sha256'])
    for row in after.values(): watch(row['candidate_object'],row['candidate_sha256'])
    watch(__file__)
    result=dict(work_package='WP-1430',native_object_verification_passed=True,original_control_reproduced_exactly=True,
        compiler_result=str(cp),compiler_result_sha256=digest(cp),rebuilt_objects=1,retained_objects=59,
        added_selected_units=sorted(targets-before.keys()),changed_dependencies=sorted(changed),added_dependencies=sorted(added),
        source_restored=True,inputs_unchanged=True,size_outputs=sizes,hardware_freeze_resolved=False,checked_files_sha256=checked)
    out=ROOT/'reports/renderer/wp1430-exterior-recovery-object-audit-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1430_OBJECT_AUDIT_PASS rebuilt=1 retained=59')

if __name__=='__main__': main()
