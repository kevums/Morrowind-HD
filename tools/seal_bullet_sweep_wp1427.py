"""Seal the closed diagnostic update without asserting a physical-console fix."""
import json
from pathlib import Path
import subprocess
from seal_preview_hardware_wp1423 import local
from prepare_bullet_sweep_wp1427 import digest, ROOT


def main():
    out = ROOT/'reports/input/wp1427-completion-v1.json'
    assert not out.exists()
    assert 'rpcs3.exe' not in subprocess.check_output(
        ['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    checked = {}
    def read(path, expected=None):
        path = local(path).resolve(strict=True)
        value = digest(path)
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path
    def load(path): return json.loads(read(path).read_bytes())
    def verify(report):
        for path, value in report.get('checked_files_sha256', {}).items():
            read(path, value)

    audit = load(ROOT/'reports/input/wp1427-hardware-package.json')
    assert audit['raw_package_verified'] and audit['finalized_header_verified']
    assert audit['raw_payloads_verified'] == 399 and audit['immutable_base_unchanged']
    assert audit['diagnostic_only'] and not audit['hardware_freeze_resolved']
    verify(audit)
    runtime = load(ROOT/'reports/input/wp1427-loader-review-v1.json')
    assert runtime['scoped_passed'] and runtime['all_owned_sessions_closed']
    assert runtime['eboot_sha256'] == audit['eboot_sha256']
    verify(runtime)
    visual = load(ROOT/'reports/input/wp1427-visual-review-v1.json')
    assert visual['name_dialog_and_ship_visible'] and not visual['physical_ps3_tested']
    host = load(ROOT/'artifacts/diagnostics/wp1427-bullet-sweep-host-v2/result.json')
    assert host['host_tests_passed'] and host['asan_ubsan'] and host['original_operations_retained']
    verify(host)
    native = load(ROOT/'reports/renderer/wp1427-bullet-sweep-link-audit-v1.json')
    assert native['verification_passed'] and native['source_restored'] and native['control_reproduced_exactly']
    verify(native)
    closure = load(ROOT/'reports/input/wp1427-package-closure-v1.json')
    assert closure['package_exit_code'] == 0 and closure['all_owned_sessions_terminal']
    assert closure['shared_lease_available'] and not closure['emulator_running']
    for directory in ('tools', 'scripts', 'config', 'docs', 'reports/input', 'reports/renderer',
                      'overlays/openmw-0.51.0', 'overlays/bullet-3.17', 'tests/fixtures'):
        for path in (ROOT/directory).glob('*1427*'):
            if path.is_file(): read(path)
    result = dict(work_package='WP-1427', version='02.58', title_id='OMWP00010',
        final_package=str(local(audit['final_package'])), final_package_sha256=audit['final_package_sha256'],
        final_package_bytes=audit['final_package_bytes'], eboot_sha256=audit['eboot_sha256'],
        exact_closed_runtime_executable=True, emulator_name_dialog_verified=True,
        all_owned_sessions_closed=True, diagnostic_only=True, physical_ps3_tested=False,
        hardware_freeze_resolved=False, full_character_creation_tested=False,
        current_stereo_retested=False, hardware_fps_verified=False, full_goal_complete=False,
        priority_order=['New Game', 'interiors', 'framerate and texture pop-in', '3D'],
        checked_files_sha256=checked)
    out.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(f'WP1427_SEALED files={len(checked)} diagnostic=1 hardware_fix=0')


if __name__ == '__main__':
    main()
