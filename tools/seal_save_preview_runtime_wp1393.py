"""Seal closed runtime evidence and unchanged hardware release identity."""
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

    review = json.loads(watch(ROOT/'reports/input/wp1393-save-preview-review-v1.json',
        'cfe10c23e634ebbb3fdd8e26f4a82bb6d38029ed2449763a757f2470fc2dd5ee'))
    assert review['evidence_integrity_passed'] and review['runtime_state'] == 'closed'
    assert review['ordinary_save_reload_observed'] and review['low_memory_capture_omission_observed']
    assert review['legacy_preview_bounded_decode_observed'] and review['native_world_readback_verified']
    assert not review['save_preview_pixels_verified'] and not review['hardware_freeze_resolved']
    assert review['original_failed_checks'] == ['menu_layout'] and not review['original_results_rewritten']
    assert len(review['checked_files_sha256']) == 968
    for path, digest in review['checked_files_sha256'].items():
        watch(path, digest)
    for path in (ROOT/'tools').glob('*wp1393.py'):
        ast.parse(watch(path).decode(), filename=str(path))
    ast.parse(watch(ROOT/'scripts/wp1393-vgamepad-ui.py').decode())
    for name in ('wp1393-save-preview-runtime.md', 'current-handoff.md'):
        watch(ROOT/'docs'/name)
    watch(ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg',
          '314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    result = dict(work_package='WP-1393', checkpoint_sealed=True,
        scoped_runtime_observations_verified=True, original_combined_gate_passed=False,
        original_failed_checks=['menu_layout'], original_results_preserved=True,
        runtime_closed=True, shared_lease_released=True, frozen_inputs_preserved=True,
        native_source_changed=False, admitted_save_preview_capture_verified=False,
        latest_hardware_package_unchanged=True, physical_ps3_evidence=False,
        hardware_freeze_resolved=False, full_goal_status='active', checked_files_sha256=checked)
    output = ROOT/'reports/input/wp1393-completion-seal-v1.json'
    assert not output.exists(), 'Keep existing seals; choose a new version'
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1393_RUNTIME_SEALED files='+str(len(checked))+' hardware_pending=1 admitted_preview_pending=1')


if __name__ == '__main__':
    main()
