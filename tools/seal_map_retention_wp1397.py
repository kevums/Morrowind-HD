"""Seal the closed WP1397 checkpoint without promoting a hardware package."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'reports/input/wp1397-completion-seal-v1.json'


def main():
    assert not OUTPUT.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or digest == expected, str(path)
        checked[str(path)] = digest
        return digest

    def read(path):
        watch(path)
        return json.loads(Path(path).read_bytes())

    review_path = ROOT/'reports/input/wp1397-map-retention-review-v1.json'
    preview_path = ROOT/'reports/input/wp1397-map-retention-preview-review-v1.json'
    review, preview = read(review_path), read(preview_path)
    assert review['passed'] and all(review['checks'].values())
    assert len(review['checks']) == 9 and review['original_runner_failed_checks'] == []
    assert preview['map_retention_passed'] and not preview['both_previews_present']
    assert preview['first_preview_encoded_and_decoded']
    assert preview['second_preview_omitted_before_transfer']
    for report in (review, preview):
        for path, digest in report['checked_files_sha256'].items():
            watch(path, digest)
    evidence = ROOT/'reports/runtime/wp1397-map-retention-0001'
    runner = read(evidence/'wp1397-map-retention-result.json')
    assert runner['passed'] and len(runner['checks']) == 60
    assert all(runner['checks'].values())
    closure = read(evidence/'host-closure.json')
    assert closure['unified_exec_exit_code'] == 0
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
    assert closure['shared_release_notified'] and not closure['lock_deleted']
    for path in (ROOT/'docs/wp1397-map-retention.md', ROOT/'docs/current-handoff.md',
                 ROOT/'tools/seal_map_retention_wp1397.py'):
        watch(path)
    package = ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    watch(package, '314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    result = dict(work_package='WP-1397', checkpoint_sealed=True, full_goal_status='active',
        native_runtime_tested=True, native_code_changed=False, new_native_build=False,
        native_identity_sha256=review['native_identity_sha256'], eboot_sha256=review['eboot_sha256'],
        map_retention_passed=True, ordinary_loads=2, completed_saves=2, save_files=3,
        explored_pixels=[s['map']['alpha_nonzero_pixels'] for s in review['saves']],
        changed_pixels=[s['map']['changed_pixel_count'] for s in review['saves']],
        native_map_workspace_bytes=262760, native_map_arena_peak_bytes=61768,
        frozen_runner_checks_passed=60, independent_review_checks_passed=9,
        completed_controller_commands=review['command_receipts'],
        host_window_observations=review['host_window_observations'],
        native_frame_hash_verified=review['native_world_readback']['image_hash'],
        native_original_jpeg_and_lossless_final_png_visually_inspected=True,
        native_frame_visual='Office, guard, doorway, lamps, crosshair and HUD visible.',
        first_save_preview_visual='Office, guard, doorway and lamps visible, without menu overlay.',
        first_save_preview_present=True, second_save_preview_present=False,
        preview_consistency_resolved=False, pause_menu_highlight_focus_issue_open=True,
        local_map_presentation_complete=False, native_load_error_path_tested=False,
        physical_ps3_tested=False, hardware_freeze_resolved=False,
        hardware_package_promoted=False, latest_hardware_package_unchanged=True,
        runtime_closed=True, shared_lease_released=True, guest_reads_while_live=False,
        review_sha256=checked[str(review_path)], preview_review_sha256=checked[str(preview_path)],
        checked_files_sha256=checked)
    OUTPUT.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(dict(checkpoint_sealed=True, checked_files=len(checked),
        full_goal_status='active', explored_pixels=result['explored_pixels'],
        changed_pixels=result['changed_pixels'], hardware_package_promoted=False), indent=2))


if __name__ == '__main__':
    main()
