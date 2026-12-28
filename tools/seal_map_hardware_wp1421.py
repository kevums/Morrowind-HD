"""Seal the private map-lighting update against its package and closed runtime evidence."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    target = ROOT/'reports/input/wp1421-completion-v1.json'; assert not target.exists()
    checked = {}

    def local(path):
        path = str(path).replace('\\', '/')
        if path.startswith('/mnt/f/'): path = 'F:/'+path[7:]
        elif path.startswith('/home/'): path = '//wsl.localhost/Ubuntu-24.04'+path
        return Path(path)

    def read(path, expected=None):
        path = local(path).resolve(strict=True); raw = path.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return raw

    def load(path, expected=None): return json.loads(read(path, expected))
    audit = load(ROOT/'reports/input/wp1421-hardware-package.json')
    assert audit['raw_package_verified'] and audit['finalized_header_verified']
    assert (audit['raw_payloads_verified'], audit['items'], audit['unchanged_wp1418_payloads']) == (399, 467, 396)
    assert audit['immutable_base_unchanged'] and audit['private_owner_intro_only']
    assert audit['exact_closed_wp1420_executable'] and audit['nighttime_map_lighting_verified']
    assert audit['menu_first_config_unchanged'] and not audit['current_binary_new_game_retested']
    for path, h in audit['checked_files_sha256'].items(): read(path, h)
    seal = load(ROOT/'reports/input/wp1420-completion-v1.json')
    assert seal['all_owned_sessions_closed'] and seal['map_brightness_improvement_observed']
    assert not seal['hardware_freeze_resolved'] and not audit['physical_ps3_tested']
    review = load(ROOT/'reports/renderer/wp1420-map-candidate-review-v2.json')
    assert review['scoped_passed'] and review['eboot_sha256'] == audit['eboot_sha256']
    closure = load(ROOT/'reports/input/wp1421-package-closure-v1.json')
    assert closure['package_exit_code'] == closure['audit_exit_code'] == 0
    assert closure['all_package_sessions_terminal'] and not closure['emulator_running']
    assert closure['shared_lease_available'] and closure['lock_retained']
    for directory in ('tools', 'config', 'docs', 'reports/input'):
        for path in (ROOT/directory).glob('*1421*'):
            if path.is_file(): read(path)
    result = dict(work_package='WP-1421-HARDWARE', version='02.54', title_id='OMWP00010',
        final_package=str(local(audit['final_package'])), final_package_bytes=audit['final_package_bytes'],
        final_package_sha256=audit['final_package_sha256'], eboot_sha256=audit['eboot_sha256'],
        raw_payloads_verified=399, finalized_header_verified=True, unchanged_wp1418_payloads=396,
        exact_closed_runtime_executable=True, nighttime_map_lighting_verified=True,
        private_owner_intro_included=True, installed_content_and_saves_preserved_by_payload_scope=True,
        menu_first_config_unchanged=True, all_owned_sessions_closed=True,
        prior_new_game_and_intro_code_retained=True, current_binary_new_game_retested=False,
        physical_ps3_tested=False, hardware_freeze_resolved=False, current_stereo_retested=False,
        hardware_fps_verified=False, production_baseline_promoted=False, full_goal_complete=False,
        files_rehashed=len(checked), checked_files_sha256=checked)
    target.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1421_SEALED files='+str(len(checked))+' private_update=1 physical=0')


if __name__ == '__main__':
    main()
