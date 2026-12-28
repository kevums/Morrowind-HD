"""Seal the map-light source, native build and closed comparison without hardware claims."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    target = ROOT/'reports/input/wp1420-completion-v1.json'; assert not target.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = checked.get(str(path)) or hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path

    def load(path): return json.loads(watch(path).read_bytes())
    native = load(ROOT/'reports/renderer/wp1420-map-sun-link-audit-v1.json')
    assert native['verification_passed'] and native['control_reproduced_exactly']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (1, 51)
    boot = load(ROOT/'artifacts/diagnostics/wp1420-map-sun-isolated-nativepack-v1/boot-isolation.json')
    assert boot['native_identity_sha256'] == native['native_identity_sha256']
    watch(ROOT/'reports/renderer/wp1420-map-sun-link-audit-v1.json', boot['native_audit_sha256'])
    watch(ROOT/'artifacts/diagnostics/wp1420-map-sun-nativepack-v2/candidate-identity.json', native['native_identity_sha256'])
    for role, version, run in [('control', 1, 1), ('control', 2, 2), ('candidate', 2, 2)]:
        review = load(ROOT/f'reports/renderer/wp1420-map-{role}-review-v{version}.json')
        assert review['scoped_passed'] and not review['failed_checks']
        assert review['all_five_native_captures_verified']
        for path, h in review['checked_files_sha256'].items(): watch(path, h)
        evidence = ROOT/f'reports/runtime/wp1420-map-{role}-{run:04d}'
        closure = load(evidence/'host-closure.json')
        assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
        assert closure['lock_retained'] and not closure['rpcs3_running']
        for path in evidence.rglob('*'):
            if path.is_file(): watch(path)
    visual = load(ROOT/'reports/renderer/wp1420-map-comparison-v2.json')
    assert visual['inspected_after_runtime_closure'] and visual['both_full_map_tabs_visible']
    for path, h in visual['checked_files_sha256'].items(): watch(path, h)
    closure = load(ROOT/'reports/input/wp1420-final-closure-v1.json')
    assert closure['all_sessions_terminal'] and closure['owned_processes_stopped'] and closure['shared_lease_available']
    cleanup = load(ROOT/'reports/renderer/wp1420-rejected-link-scratch-cleanup-v1.json')
    assert cleanup['originals_unchanged'] and cleanup['failed_receipt_retained']
    for pattern in ('wp1420-map-sun-source-*', 'wp1420-map-sun-host-*', 'wp1420-map-sun-native-objects-*',
        'wp1420-map-sun-nativepack-*', 'wp1420-map-sun-isolated-nativepack-*'):
        for directory in (ROOT/'artifacts/diagnostics').glob(pattern):
            for path in directory.rglob('*'):
                if path.is_file(): watch(path)
    for directory in ('tools', 'scripts', 'docs', 'tests/renderer', 'tests/fixtures',
        'overlays/openmw-0.51.0', 'reports/input', 'reports/renderer'):
        for path in (ROOT/directory).glob('*1420*'):
            if path.is_file(): watch(path)
    result = dict(work_package='WP-1420', source_and_native_checks_passed=True,
        native_control_elf_reproduced_exactly=True, rebuilt_game_objects=1, retained_game_objects=51,
        closed_scoped_runtime_checks_passed=True, both_full_map_tabs_visible=True,
        map_brightness_improvement_observed=visual['map_brightness_improvement_observed'],
        map_rendering_complete=False, original_failed_attempts_retained=True,
        all_owned_sessions_closed=True, latest_hardware_package='WP1418 v2.53',
        hardware_package_changed=False, physical_ps3_tested=False, hardware_freeze_resolved=False,
        stereo_retested=False, fps_established=False, production_baseline_promoted=False,
        full_goal_complete=False, files_rehashed=len(checked), checked_files_sha256=checked)
    target.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1420_SEALED files='+str(len(checked))+' map_brighter='+str(result['map_brightness_improvement_observed'])+' physical=0')


if __name__ == '__main__':
    main()
