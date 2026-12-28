"""Seal the tested stack fix candidate, retaining physical acceptance as pending."""
import json
from pathlib import Path
import subprocess
from seal_preview_hardware_wp1423 import local
from build_main_stack_wp1428 import ROOT,digest

def main():
    out=ROOT/'reports/input/wp1428-completion-v1.json'; assert not out.exists()
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist','/FI','IMAGENAME eq rpcs3.exe','/NH'],text=True).lower()
    checked={}
    def watch(p,h=None):
        p=local(p).resolve(strict=True); v=digest(p)
        assert h is None or h==v,str(p); checked[str(p)]=v; return p
    def load(p): return json.loads(watch(p).read_bytes())
    def verify(r):
        for p,h in r.get('checked_files_sha256',{}).items(): watch(p,h)
    package=load(ROOT/'reports/input/wp1428-hardware-package.json')
    assert package['raw_package_verified'] and package['finalized_header_verified'] and package['raw_payloads_verified']==399
    assert package['immutable_base_unchanged'] and package['explicit_main_stack_bytes']==1048576 and not package['hardware_freeze_resolved']
    verify(package)
    runtime=load(ROOT/'reports/input/wp1428-loader-review-v1.json')
    assert runtime['scoped_passed'] and runtime['all_owned_sessions_closed'] and runtime['eboot_sha256']==package['eboot_sha256']
    verify(runtime)
    visual=load(ROOT/'reports/input/wp1428-visual-review-v1.json')
    assert visual['name_dialog_and_ship_visible'] and not visual['physical_ps3_tested']
    assert visual['runtime_review_sha256']==digest(ROOT/'reports/input/wp1428-loader-review-v1.json')
    watch(visual['native_image'],visual['native_image_sha256'])
    comparison=load(ROOT/'reports/input/wp1428-stack-comparison-v1.json')
    assert comparison['candidate_passed'] and comparison['both_sessions_closed'] and comparison['code_identical']
    verify(comparison)
    native=load(ROOT/'reports/renderer/wp1428-main-stack-link-audit-v2.json')
    assert native['verification_passed'] and native['source_restored'] and native['control_reproduced_exactly']
    assert native['retained_game_objects']==60 and native['rebuilt_game_objects']==0 and native['explicit_main_stack_bytes']==1048576
    verify(native)
    closure=load(ROOT/'reports/input/wp1428-package-closure-v1.json')
    assert closure['all_owned_sessions_terminal'] and closure['package_exit_code']==0 and closure['shared_lease_available']
    hardware=load(ROOT/'reports/input/wp1428-hardware-freeze-review-v1.json')
    for row in hardware['files']: watch(ROOT/'reports/hardware/wp1428-new-game-freeze-20260926'/row['name'],row['sha256'])
    for folder in ('tools','scripts','config','docs','reports/input','reports/renderer','tests/fixtures'):
        for p in (ROOT/folder).glob('*1428*'):
            if p.is_file(): watch(p)
    watch(ROOT/'platform/ps3/runtime/ProcessParameters.c')
    result=dict(work_package='WP-1428',version='02.59',title_id='OMWP00010',final_package=str(local(package['final_package'])),
        final_package_sha256=package['final_package_sha256'],final_package_bytes=package['final_package_bytes'],eboot_sha256=package['eboot_sha256'],
        exact_closed_runtime_executable=True,emulator_name_dialog_verified=True,explicit_main_stack_bytes=1048576,
        small_stack_reproduced_physical_boundary=comparison['small_stack_reproduced_physical_boundary'],
        all_owned_sessions_closed=True,stack_fix_candidate=True,diagnostic_only=False,physical_ps3_tested=False,
        hardware_freeze_resolved=False,full_character_creation_tested=False,current_stereo_retested=False,
        hardware_fps_verified=False,full_goal_complete=False,
        priority_order=['New Game','interiors','framerate and texture pop-in','3D'],checked_files_sha256=checked)
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1428_SEALED files='+str(len(checked))+' hardware_acceptance_pending=1')

if __name__=='__main__': main()
