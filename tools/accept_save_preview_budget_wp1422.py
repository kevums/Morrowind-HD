"""Record the inspected closed frames and select the tested rolling overlay."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}
    def watch(path):
        path = Path(path).resolve(strict=True)
        checked[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        return checked[str(path)]
    reviews = []
    for run in (1, 2):
        path = ROOT/f'reports/renderer/wp1422-save-preview-review-v{run}.json'
        watch(path); review = json.loads(path.read_bytes())
        assert review['frame_fnv_verified'] and review['lossless_conversion_verified']
        assert review['scoped_passed'] == (run == 2)
        watch(review['frame_png']); reviews.append(review)
    overlay = ROOT/'overlays/openmw-0.51.0/wp1422-ps3-save-preview-budget.patch'
    previous = ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-source-v2/wp1422-ps3-save-preview-budget.patch'
    accepted = ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-source-v3/wp1422-ps3-save-preview-budget.patch'
    assert overlay.read_bytes() == previous.read_bytes()
    previous_hash = watch(previous); accepted_hash = watch(accepted)
    overlay.write_bytes(accepted.read_bytes()); assert watch(overlay) == accepted_hash
    watch(__file__)
    target = ROOT/'reports/renderer/wp1422-save-preview-acceptance-v1.json'
    assert not target.exists()
    result = dict(work_package='WP-1422', inspected_after_runtime_closure=True,
        both_native_frames_inspected=True, thumbnail_visible_in_both=True,
        thumbnail_observation='Seyda Neen buildings, ground and torch-bearing NPC appear in the right preview; it is a dark nighttime image, not an empty black rectangle.',
        live_window_route_observed='Load thumbnail at title; ordinary saved world loaded; pause Load thumbnail; cancel to pause; cancel to world with HUD restored.',
        gameplay_return_observed=True, movement_tested=False,
        first_observation_failed_diagnostic_check=True, corrected_observation_checks_passed=56,
        native_decoder_workspace=177688, native_arena_high_water=26560,
        native_admission_free_bytes=[44277760, 12820480],
        observed_wp1419_low_memory_value_reproduced_natively=False,
        low_memory_regression_tested_with_modeled_kernel=True,
        source_v2_retained_patch_sha256=previous_hash, selected_source_v3_patch_sha256=accepted_hash,
        separate_time_played_formatting_issue_retained=True,
        physical_ps3_tested=False, hardware_freeze_resolved=False, fps_established=False,
        checked_files_sha256=checked)
    target.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1422_ACCEPTED closed_native_preview=1 source_v3_selected=1 physical=0')


if __name__ == '__main__': main()
