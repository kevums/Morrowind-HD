"""Seal WP1394 closed evidence without promoting the failed preview experiment."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        assert expected is None or digest == expected, str(path)
        checked[str(path)] = digest
        return raw

    review = json.loads(watch(ROOT/'reports/input/wp1394-interior-preview-review-v1.json',
        '095eed2de995815065ddaa5e9341808dff91ff9aa7df61618f9cf7bd8b78ce4e'))
    assert review['evidence_integrity_passed'] and review['runtime_state'] == 'closed'
    assert review['ordinary_loads'] == 3 and review['completed_saves'] == 2
    assert review['low_memory_capture_omission_observed'] and review['native_world_readback_verified']
    assert not review['save_preview_pixels_verified'] and not review['hardware_freeze_resolved']
    assert len(review['original_failed_checks']) == 8 and not review['original_results_rewritten']
    assert len(review['checked_files_sha256']) == 1070
    for path, digest in review['checked_files_sha256'].items():
        watch(path, digest)
    for path in (ROOT/'tools').glob('*wp1394.py'):
        ast.parse(watch(path).decode(), filename=str(path))
    ast.parse(watch(ROOT/'scripts/wp1394-vgamepad-ui.py').decode())
    for name in ('wp1394-interior-save-preview.md', 'current-handoff.md'):
        watch(ROOT/'docs'/name)
    watch(ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg',
          '314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    result = dict(work_package='WP-1394', checkpoint_sealed=True,
        scoped_runtime_observations_verified=True, original_combined_gate_passed=False,
        original_failed_checks=review['original_failed_checks'], original_results_preserved=True,
        runtime_closed=True, shared_lease_released=True, frozen_inputs_preserved=True,
        native_source_changed=False, admitted_save_preview_capture_verified=False,
        latest_hardware_package_unchanged=True, physical_ps3_evidence=False,
        hardware_freeze_resolved=False, full_goal_status='active', checked_files_sha256=checked)
    output = ROOT/'reports/input/wp1394-completion-seal-v1.json'
    assert not output.exists(), 'Keep existing seals'
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1394_RUNTIME_SEALED files='+str(len(checked))+' hardware_pending=1 admitted_preview_pending=1')


if __name__ == '__main__':
    main()
