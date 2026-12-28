"""Seal the private preview update against its audited package and runtime."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def local(path):
    text = str(path).replace('\\', '/')
    if text.startswith('/mnt/') and len(text) > 7 and text[6] == '/':
        text = text[5].upper()+':/'+text[7:]
    elif text.startswith('/') and not text.startswith('//'):
        text = '//wsl.localhost/Ubuntu-24.04'+text
    return Path(text)


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    target = ROOT/'reports/input/wp1423-completion-v1.json'; assert not target.exists()
    checked = {}
    def read(path, expected=None):
        path = local(path).resolve(strict=True); raw = path.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return raw
    def load(path, expected=None): return json.loads(read(path, expected))
    audit = load(ROOT/'reports/input/wp1423-hardware-package.json')
    assert audit['raw_package_verified'] and audit['finalized_header_verified']
    assert (audit['raw_payloads_verified'], audit['items'], audit['unchanged_wp1421_payloads']) == (399, 467, 396)
    assert audit['immutable_base_unchanged'] and audit['private_owner_intro_only']
    assert audit['exact_closed_wp1422_executable'] and audit['thumbnail_display_verified']
    assert audit['menu_first_config_unchanged'] and not audit['current_binary_new_game_retested']
    for path, h in audit['checked_files_sha256'].items(): read(path, h)
    seal = load(ROOT/'reports/input/wp1422-completion-v1.json')
    assert seal['all_owned_sessions_closed'] and seal['thumbnail_visually_verified']
    assert not seal['hardware_freeze_resolved'] and not audit['physical_ps3_tested']
    review = load(ROOT/'reports/renderer/wp1422-save-preview-review-v2.json')
    assert review['scoped_passed'] and review['eboot_sha256'] == audit['eboot_sha256']
    assert review['checks_passed'] == review['checks_total'] == 56
    closure = load(ROOT/'reports/input/wp1423-package-closure-v1.json')
    assert closure['package_exit_code'] == closure['audit_exit_code'] == 0
    assert closure['all_package_sessions_terminal'] and not closure['emulator_running']
    assert closure['shared_lease_available'] and closure['lock_retained']
    for directory in ('tools', 'scripts', 'config', 'docs', 'reports/input'):
        for path in (ROOT/directory).glob('*1423*'):
            if path.is_file(): read(path)
    result = dict(work_package='WP-1423-HARDWARE', version='02.55', title_id='OMWP00010',
        previous_goal_turn='progress', final_package=str(local(audit['final_package'])),
        final_package_bytes=audit['final_package_bytes'], final_package_sha256=audit['final_package_sha256'],
        eboot_sha256=audit['eboot_sha256'], raw_payloads_verified=399, finalized_header_verified=True,
        unchanged_wp1421_payloads=396, exact_closed_runtime_executable=True, thumbnail_display_verified=True,
        map_lighting_code_retained=True, current_map_lighting_retested=False,
        private_owner_intro_included=True, installed_content_and_saves_preserved_by_payload_scope=True,
        menu_first_config_unchanged=True, all_owned_sessions_closed=True,
        prior_new_game_and_intro_code_retained=True, current_binary_new_game_retested=False,
        physical_ps3_tested=False, hardware_freeze_resolved=False, current_stereo_retested=False,
        hardware_fps_verified=False, production_baseline_promoted=False, full_goal_complete=False,
        files_rehashed=len(checked), checked_files_sha256=checked)
    target.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1423_SEALED files='+str(len(checked))+' private_update=1 physical=0')


if __name__ == '__main__': main()
