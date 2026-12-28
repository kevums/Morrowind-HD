"""Seal the tested update; physical acceptance remains a separate, pending result."""
import json
import subprocess
from pathlib import Path
from prepare_epa_heap_wp1429 import ROOT,digest
from seal_preview_hardware_wp1423 import local
from build_main_stack_wp1428 import parameters,code_sections

def main():
    out=ROOT/'reports/input/wp1429-completion-v1.json'; assert not out.exists()
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist','/FI','IMAGENAME eq rpcs3.exe','/NH'],text=True).lower()
    checked={}
    def watch(p,h=None):
        p=local(p).resolve(strict=True); value=digest(p); assert h is None or h==value,str(p)
        checked[str(p)]=value; return p
    def load(p): return json.loads(watch(p).read_bytes())
    def verify(r):
        for p,h in r.get('checked_files_sha256',{}).items(): watch(p,h)
    package=load(ROOT/'reports/input/wp1429-hardware-package.json')
    assert package['raw_package_verified'] and package['finalized_header_verified'] and package['raw_payloads_verified']==399
    assert package['immutable_base_unchanged'] and package['epa_heap_scratch'] and not package['hardware_freeze_resolved']
    verify(package)
    for suffix in ('','-64k'):
        r=load(ROOT/f'reports/input/wp1429-loader{suffix}-review-v1.json')
        assert r['scoped_passed'] and r['all_owned_sessions_closed']; verify(r)
        if not suffix: assert r['eboot_sha256']==package['eboot_sha256']
    visual=load(ROOT/'reports/input/wp1429-visual-review-v1.json')
    assert visual['name_dialog_and_ship_visible'] and not visual['physical_ps3_tested']
    assert visual['runtime_review_sha256']==digest(ROOT/'reports/input/wp1429-loader-review-v1.json')
    watch(visual['native_image'],visual['native_image_sha256'])
    native=load(ROOT/'reports/renderer/wp1429-epa-heap-link-audit-v1.json')
    assert native['verification_passed'] and native['source_restored'] and native['control_reproduced_exactly']
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(1,59); verify(native)
    isolation=load(ROOT/'reports/renderer/wp1429-epa-heap-isolation-audit-v1.json')
    assert isolation['passed'] and isolation['eboot_sha256']==package['eboot_sha256']; verify(isolation)
    stack=load(ROOT/'reports/input/wp1429-native-stack-analysis-v1.json')
    assert stack['candidate_penetration_frame_bytes']==2112 and stack['original_penetration_frame_bytes']==39152; verify(stack)
    comparison=load(ROOT/'reports/input/wp1429-stack-comparison-v1.json')
    assert comparison['both_new_observations_passed'] and comparison['epa_completed_on_small_stack']; verify(comparison)
    iso=ROOT/'artifacts/diagnostics/wp1429-epa-heap-isolated-nativepack-v1'
    linked=watch(iso/'openmw-wp1429-runtime-linked.elf',native.get('isolated_sha256')).read_bytes()
    parameters(linked,None)
    stress=watch(ROOT/'artifacts/diagnostics/wp1429-epa-heap-64k-isolated-nativepack-v1/openmw-wp1429-runtime-linked.elf').read_bytes()
    assert code_sections(stress)==code_sections(linked)
    assembly=watch(ROOT/'artifacts/diagnostics/wp1429-epa-heap-native-objects-v1/assembly.txt').read_text()
    entry=assembly.split('0000000000000000 <.btGjkEpaSolver2::Penetration(',1)[1]
    assert 'stdu    r1,-2112(r1)' in entry[:2400]
    assert 'ori     r3,r3,37024' in entry and 'btAlignedAllocInternal(unsigned long, int)' in entry
    host=load(ROOT/'artifacts/diagnostics/wp1429-epa-heap-host-v1/result.json'); verify(host)
    assert host['host_tests_passed'] and host['collision_results_identical'] and host['allocation_failure_unwound']
    closure=load(ROOT/'reports/input/wp1429-package-closure-v1.json')
    assert closure['all_owned_sessions_terminal'] and closure['package_exit_code']==0 and closure['shared_lease_available']
    hardware=load(ROOT/'reports/input/wp1429-hardware-boot-review-v1.json')
    for row in hardware['files']: watch(ROOT/'reports/hardware/wp1429-boot-freeze-20260926'/row['name'],row['sha256'])
    for folder in ('tools','scripts','config','docs','reports/input','reports/renderer','tests/fixtures','overlays/bullet-3.17'):
        for p in (ROOT/folder).glob('*1429*'):
            if p.is_file(): watch(p)
    result=dict(work_package='WP-1429',version='02.60',title_id='OMWP00010',final_package=str(local(package['final_package'])),
        final_package_sha256=package['final_package_sha256'],final_package_bytes=package['final_package_bytes'],
        eboot_sha256=package['eboot_sha256'],exact_closed_runtime_executable=True,emulator_name_dialog_verified=True,
        private_64k_stack_stress_passed=True,process_parameters_unchanged_from_wp1427=True,
        epa_stack_frame_before=39152,epa_stack_frame_after=2112,epa_aligned_heap_bytes=37024,
        rebuilt_game_objects=1,retained_game_objects=59,all_owned_sessions_closed=True,
        physical_ps3_tested=False,hardware_freeze_resolved=False,wp1428_boot_fault_exact_cause_unresolved=True,
        full_character_creation_tested=False,current_stereo_retested=False,hardware_fps_verified=False,full_goal_complete=False,
        priority_order=['New Game','interiors','framerate and texture pop-in','3D'],checked_files_sha256=checked)
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1429_SEALED files='+str(len(checked))+' hardware_acceptance_pending=1',flush=True)
if __name__=='__main__': main()
