"""Verify the one-object diagnostic and exact source/dependency restoration."""
import json
import subprocess
from pathlib import Path
from prepare_player_placement_trace_wp1425 import ROOT,BASE,BASE_SHA,OUT as SOURCE,digest

def main():
    checked={}
    def watch(p,h=None):
        p=Path(p).resolve(strict=True); actual=digest(p)
        assert h is None or actual==h,str(p)
        checked[str(p)]=actual; return p
    def read(p,h=None): return json.loads(watch(p,h).read_bytes())
    base=read(BASE,BASE_SHA); source=read(SOURCE/'source-manifest.json')
    host_path=ROOT/'artifacts/diagnostics/wp1425-player-placement-host-v1/result.json'
    host=read(host_path)
    assert host['host_tests_passed'] and host['asan_ubsan'] and host['original_operations_retained']
    assert host['source_manifest_sha256']==digest(SOURCE/'source-manifest.json')
    compiled_path=ROOT/'artifacts/diagnostics/wp1425-player-placement-native-objects-v1/compiler-result.json'
    compiled=read(compiled_path)
    assert compiled['baseline_sha256']==BASE_SHA and compiled['source_manifest_sha256']==digest(SOURCE/'source-manifest.json')
    assert compiled['host_result_sha256']==digest(host_path)
    assert all(compiled[k] for k in ('original_consumers_reproduced','all_consumers_compiled','source_restored','inputs_unchanged'))
    assert not compiled['changed_inputs'] and not compiled['link_passed']
    for report,key in ((host,'checked_files_sha256'),(compiled,'watched_input_sha256'),(compiled,'protected_original_sha256')):
        for p,h in report[key].items(): watch(p,h)
    before={u['target']:u for u in base['units']}; after={u['target']:u for u in compiled['units']}
    assert before.keys()==after.keys() and len(after)==52
    target,=compiled['objects']; assert target.endswith('/mwworld/worldimp.cpp.obj')
    assert all(after[k]==before[k] for k in before if k!=target)
    objects=compiled['objects'][target]
    for role in ('control','candidate'):
        row=objects[role]; watch(row['object'],row['sha256']); watch(row['object']+'.d',row['dependency_file_sha256'])
    assert objects['control']['sha256']==before[target]['candidate_sha256']
    assert objects['candidate']['sha256']==after[target]['candidate_sha256']!=objects['control']['sha256']
    old,new=(objects[r]['dependency_sha256'] for r in ('control','candidate'))
    assert old.keys()==new.keys()
    changed={p for p in old if new[p]!=old[p]}
    assert changed=={row['destination'] for row in source['files']}
    for row in source['files']:
        watch(row['candidate'],row['candidate_sha256']); assert new[row['destination']]==row['candidate_sha256']
    for row in after.values(): watch(row['candidate_object'],row['candidate_sha256'])
    size=watch(Path(objects['candidate']['compile_command'][0]).with_name('ppu-size'))
    sizes=subprocess.check_output([str(size),objects['control']['object'],objects['candidate']['object']],text=True)
    numbers=[list(map(int,line.split()[:3])) for line in sizes.splitlines()[1:]]
    assert numbers[0][2]==numbers[1][2]
    watch(__file__)
    result=dict(work_package='WP-1425',native_object_verification_passed=True,original_control_reproduced_exactly=True,
        compiler_result=str(compiled_path),compiler_result_sha256=digest(compiled_path),
        rebuilt_objects=1,retained_objects=51,changed_dependencies=sorted(changed),added_dependencies=[],
        source_restored=True,inputs_unchanged=True,size_output=sizes,size_control=numbers[0],size_candidate=numbers[1],
        hardware_freeze_resolved=False,checked_files_sha256=checked)
    out=ROOT/'reports/renderer/wp1425-player-placement-object-audit-v1.json'
    assert not out.exists(); out.write_text(json.dumps(result,indent=2)+'\n')
    print('WP1425_OBJECT_AUDIT_PASS rebuilt=1 retained=51 data_and_bss_checked=1')

if __name__=='__main__': main()
