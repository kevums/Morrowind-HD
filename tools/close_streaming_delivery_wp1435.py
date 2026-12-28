"""Seal a build-checked hardware candidate without launching RPCS3."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def local(p): return Path(p.replace('/mnt/f/','F:/')) if str(ROOT).startswith('F:') else Path(p)

def main():
    package_path=ROOT/'reports/input/wp1435-hardware-package.json'
    package=json.loads(package_path.read_bytes())
    native_path=ROOT/'reports/renderer/wp1435-exterior-heap-link-audit-v1.json'
    native=json.loads(native_path.read_bytes())
    host_path=ROOT/'artifacts/diagnostics/wp1435-exterior-heap-host-v1/result.json'
    host=json.loads(host_path.read_bytes())
    state_path=ROOT/'reports/input/wp1435-no-emulator-state.json'
    state=json.loads(state_path.read_bytes())
    assert state['rpcs3_process_count']==0 and state['shared_lease_available']
    assert package['raw_package_verified'] and package['finalized_header_verified']
    assert native['verification_passed'] and native['source_restored']
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(4,56)
    assert host['host_tests_passed'] and host['asan_ubsan'] and host['exact_prune_method_extracted']
    assert host['real_osg_refcounts_and_parents'] and host['prior_return_and_admission_tests_passed']
    final=local(package['final_package']); assert digest(final)==package['final_package_sha256']
    readme=final.parent/'HARDWARE-TEST.txt'; assert not readme.exists()
    readme.write_bytes(('WP1435 v2.65 - persistent, faster exterior streaming candidate\n\n'
        'Install over the existing OMWP00010 installation. Saves are not included or replaced.\n'
        'Use 720p 2D. This includes the WP1434 nearer-object replacement and faster\n'
        'cadence, plus selective native cache cleanup, a fixed candidate queue and\n'
        'idle retry backoff. New Game/EPA fixes are retained.\n\n'
        'Native PS3 build, import/isolation/package checks and host sanitizer tests passed.\n'
        'WP1435 has not been run in RPCS3 or on hardware. RPCS3 remains closed at\n'
        'the owner request. The earlier WP1434 observation ended before a full return trip.\n\n'
        'When convenient, test: load the door-facing save, enter/leave the office,\n'
        'walk across the bridge and well beyond the originally loaded area, then\n'
        'return. Repeat the trip without reloading the save. Check nearby trees,\n'
        'foliage and buildings and how quickly they appear.\n\n'
        'Before relaunching, preserve logs from the same run:\n'
        '/dev_hdd0/tmp/openmw_ps3_w1435_exterior_transition.txt\n'
        '/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt\n'
        'openmw-wp1159.log\n\n'
        'SHA256 '+digest(final)+'\n').encode())
    report=dict(work_package='WP-1435-DELIVERY',version='02.65',title_id='OMWP00010',
        final_package=str(final),final_package_sha256=digest(final),final_package_bytes=final.stat().st_size,
        eboot_sha256=package['eboot_sha256'],native_build_verified=True,host_sanitizers_passed=True,
        exact_native_prune_method_tested_with_real_osg=True,owner_requested_no_rpcs3=True,
        rpcs3_kept_closed=True,runtime_tested=False,physical_ps3_tested=False,
        return_trip_and_swamp_acceptance=False,hardware_fps_verified=False,current_stereo_retested=False,
        full_goal_complete=False,checked_files_sha256={str(p.relative_to(ROOT)):digest(p) for p in
            (package_path,native_path,host_path,state_path,readme,Path(__file__))})
    out=ROOT/'reports/input/wp1435-delivery-closure-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps({k:report[k] for k in ('final_package','final_package_bytes','final_package_sha256','runtime_tested')}))

if __name__=='__main__': main()
