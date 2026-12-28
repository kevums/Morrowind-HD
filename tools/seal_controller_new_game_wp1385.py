"""Seal the manually inspected starting-ship image and owned-window observations."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspected-native-sha256',required=True)
    args = parser.parse_args()
    output = ROOT/'reports/input/wp1385-new-game-visual-v1.json'
    assert not output.exists()
    evidence = ROOT/'reports/runtime/wp1385-new-game-rpcs3-0001'
    review_path = ROOT/'reports/input/wp1385-new-game-review-v1.json'
    checked = {}
    def watch(path,expected=None):
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        assert expected is None or sha == expected,str(path)
        checked[str(path.relative_to(ROOT))] = sha
        return data
    review = json.loads(watch(review_path))
    assert review['closed_and_audited'] and review['scoped_runtime_checks_passed']
    assert review['ordinary_new_game_dispatch_complete'] and review['name_entry_verified']
    assert review['pixel_fnv_verified'] and review['lossless_conversion_verified']
    assert args.inspected_native_sha256 == review['png_sha256']
    watch(evidence/'new-game-native.png',args.inspected_native_sha256)
    hosts = []
    for path in sorted(evidence.glob('host-????.json')):
        row = json.loads(watch(path))
        assert not row['guest_log_read'] and not row['guest_memory_read'] and not row['native_framebuffer_proof']
        watch(path.with_suffix('.png'),row['png_sha256'])
        hosts.append(dict(file=path.with_suffix('.png').name,sha256=row['png_sha256']))
    assert len(hosts) >= 7
    reconstruction_path = ROOT/'reports/input/wp1385-delivery-tool-reconstruction-v1.json'
    reconstruction = json.loads(watch(reconstruction_path))
    assert reconstruction['passed'] and reconstruction['generated_tools_reconstructed'] == 6
    for name,sha in reconstruction['checked_files_sha256'].items():
        watch(ROOT/name.replace('\\','/'),sha)
    retry_path = ROOT/'reports/input/wp1385-retry-tool-derivation-v1.json'
    retry = json.loads(watch(retry_path))
    assert retry['passed'] and retry['offline_only']
    assert not retry['original_runtime_result_modified'] and not retry['original_tools_modified']
    assert retry['generated_tools_reconstructed'] == 3
    for field in ('sources_sha256','outputs_sha256'):
        for name,sha in retry[field].items():
            watch(ROOT/name.replace('\\','/'),sha)
    watch(ROOT/'tools/derive_controller_retry_review_wp1385.py',retry['deriver_sha256'])
    assert not review['original_runner_passed'] and review['helper_completion_rechecked']
    assert review['original_failed_checks'] == ['controller_helper_completed']
    watch(Path(__file__))
    result = dict(work_package='WP-1385',framebuffer_inspected=True,starting_ship_visible=True,
        review_sha256=hashlib.sha256(review_path.read_bytes()).hexdigest(),
        png_sha256=args.inspected_native_sha256,owned_window_captures=hosts,
        ordinary_controller_name_entry_and_tutorial_dismissal_observed=True,
        name_confirm_short_press_missed=True,name_confirm_long_press_retry_succeeded=True,
        original_runner_passed=False,original_runner_result_preserved=True,
        helper_completion_rechecked_with_eight_commands=True,
        observations={'host-0002.png':'Main menu with New Game highlighted.',
                      'host-0006.png':'On-screen name keyboard over the starting ship.',
                      'host-0007.png':'Keyboard contains name 1.',
                      'host-0011.png':'Name dialog remains after the short confirmation press.',
                      'host-0012.png':'Longer retry dismisses the name dialog.',
                      'host-0013.png':'Movement tutorial appears.',
                      'host-0014.png':'Tutorial dismissed; ship, Jiub and walking guard visible.'},
        no_internal_chargen_automation=True,full_chargen_accepted=False,
        physical_ps3_evidence=False,hardware_freeze_resolved=False,hardware_fps_verified=False,
        intro_movie_playback_validated=False,stereo_retested_on_this_image=False,
        remaining_issues=['Gamepad tutorial retains mouse-look wording.',
                          'Physical New Game and stereo freezes still require hardware evidence.',
                          'Map/menu correctness, complete release/save/reload and full performance targets remain open.'],
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(dict(passed=True,host_images=len(hosts),png_sha256=args.inspected_native_sha256)))


if __name__ == '__main__':
    main()
