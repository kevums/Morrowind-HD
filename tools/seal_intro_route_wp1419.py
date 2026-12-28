"""Seal the closed route while retaining the full-intro failure and UI limits."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(
        ['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    target = ROOT / 'reports/input/wp1419-completion-v1.json'
    assert not target.exists()
    checked = {}

    def read(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        assert expected is None or expected == digest, str(path)
        checked[str(path)] = digest
        return raw

    def load(path):
        return json.loads(read(path))

    assessment = load(ROOT / 'reports/input/wp1419-route-assessment-v1.json')
    assert assessment['all_owned_sessions_closed']
    assert assessment['ordinary_character_creation_release_save_reload_passed']
    assert not assessment['original_full_intro_review_passed']
    assert not assessment['full_intro_in_this_route_verified']
    assert not assessment['load_menu_thumbnail_display_passed']
    for path, digest in assessment['checked_files_sha256'].items():
        read(path, digest)
    visual = load(ROOT / 'reports/input/wp1419-visual-v1.json')
    assert visual['inspected_after_runtime_closure']
    assert visual['native_scene_and_hud_verified'] and visual['saved_preview_scene_verified']
    for row in visual['images']:
        read(row['path'], row['sha256'])
    for directory in ('tools', 'scripts', 'docs', 'reports/input'):
        for path in (ROOT / directory).glob('*1419*'):
            if path.is_file():
                read(path)
    result = dict(work_package='WP-1419', all_owned_sessions_closed=True,
        original_full_intro_route_passed=False,
        ordinary_character_creation_release_save_reload_passed=True,
        fresh_save_metadata_verified=True, saved_thumbnail_valid=True,
        load_menu_thumbnail_display_passed=False, original_failures_preserved=True,
        eboot_sha256=assessment['eboot_sha256'],
        latest_hardware_package='WP1418 v2.53', hardware_package_changed=False,
        physical_ps3_tested=False, hardware_freeze_resolved=False,
        current_stereo_retested=False, fps_established=False,
        production_baseline_promoted=False, full_goal_complete=False,
        files_rehashed=len(checked), checked_files_sha256=checked)
    target.write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print('WP1419_SEALED files=' + str(len(checked)) + ' route=1 full_intro_route=0 physical=0')


if __name__ == '__main__':
    main()
