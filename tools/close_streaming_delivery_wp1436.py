"""Seal the streaming candidate and its checks without running the emulator."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    inputs = {}

    def read(relative):
        path = ROOT / relative
        inputs[relative] = digest(path)
        return json.loads(path.read_bytes())

    package = read('reports/input/wp1436-hardware-package.json')
    native = read('reports/renderer/wp1436-exterior-heap-link-audit-v1.json')
    host = read('artifacts/diagnostics/wp1436-exterior-heap-host-v1/result.json')
    prior = read('artifacts/diagnostics/wp1435-exterior-heap-host-v1/result.json')
    state = read('reports/input/wp1436-no-emulator-state.json')
    assert state['rpcs3_process_count'] == 0 and state['shared_lease_available']
    assert package['raw_package_verified'] and package['finalized_header_verified']
    assert native['verification_passed'] and native['source_restored']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (1, 59)
    assert host['host_tests_passed'] and host['asan_ubsan']
    assert host['actual_scene_gate_and_completion_extracted'] and host['legacy_short_walk_rescan_reproduced']
    assert prior['host_tests_passed'] and prior['exact_prune_method_extracted'] and prior['real_osg_refcounts_and_parents']
    final = package['final_package']
    if str(ROOT).startswith('F:'):
        final = final.replace('/mnt/f/', 'F:/')
    final = Path(final)
    assert digest(final) == package['final_package_sha256']
    readme = final.parent / 'HARDWARE-TEST.txt'
    assert not readme.exists()
    readme.write_bytes(('WP1436 v2.66 - persistent exterior streaming candidate\n\n'
        'Install over the existing OMWP00010 installation. Saves are not included or replaced.\n'
        'Use 720p 2D. This retains the accepted New Game/EPA fixes and adds:\n'
        '- nearer-object replacement while keeping retired references eligible for return;\n'
        '- faster bounded streaming batches;\n'
        '- selective native cache cleanup that preserves live mesh/texture handles;\n'
        '- fixed-size candidate selection and reduced idle retry work.\n\n'
        'Host sanitizer, native PS3 build, import, isolation and package checks passed.\n'
        'WP1436 has not been run in RPCS3 or on hardware. The emulator stays closed\n'
        'at the owner request. Return-trip coverage, swamp coverage and hardware speed\n'
        'are not verified. 3D remains a later priority.\n\n'
        'When convenient: load the door-facing save, enter/leave the office, walk\n'
        'across the bridge and beyond the originally loaded area, then return.\n'
        'Repeat without reloading. Check trees, foliage, buildings and loading speed.\n\n'
        'Preserve matching logs before relaunching:\n'
        '/dev_hdd0/tmp/openmw_ps3_w1436_exterior_transition.txt\n'
        '/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt\n'
        'openmw-wp1159.log\n\n'
        'SHA256 ' + digest(final) + '\n').encode())
    inputs[str(readme.relative_to(ROOT))] = digest(readme)
    inputs[str(Path(__file__).relative_to(ROOT))] = digest(__file__)
    report = dict(work_package='WP-1436-DELIVERY', version='02.66', title_id='OMWP00010',
        final_package=str(final), final_package_sha256=digest(final), final_package_bytes=final.stat().st_size,
        eboot_sha256=package['eboot_sha256'], native_build_verified=True, host_sanitizers_passed=True,
        owner_requested_no_rpcs3=True, rpcs3_kept_closed=True, runtime_tested=False,
        physical_ps3_tested=False, return_trip_and_swamp_acceptance=False, hardware_fps_verified=False,
        current_stereo_retested=False, full_goal_complete=False, checked_files_sha256=inputs)
    out = ROOT / 'reports/input/wp1436-delivery-closure-v1.json'
    assert not out.exists()
    out.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps({k: report[k] for k in ('final_package', 'final_package_bytes', 'final_package_sha256', 'runtime_tested')}))


if __name__ == '__main__':
    main()
