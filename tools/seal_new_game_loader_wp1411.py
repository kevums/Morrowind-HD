"""Freeze closed loader evidence and its limits without changing the hardware package."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT/'reports/input/wp1411-completion-v1.json'
    assert not output.exists()
    checked = {}

    def read(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        value = hashlib.sha256(raw).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return raw

    def load(path): return json.loads(read(path))

    review = load(ROOT/'reports/input/wp1411-loader-mono-review-v1.json')
    assert review['closed_and_audited'] and review['scoped_checks_passed'] and len(review['checks']) == 62
    closure = load(Path(review['evidence'])/'host-closure.json')
    assert closure['exit_code'] == 0 and closure['owned_processes_stopped']
    assert closure['exclusive_lease_probe_passed'] and closure['lock_retained'] and not closure['rpcs3_running']
    boundary = load(ROOT/'reports/input/wp1411-loader-boundary-review-v1.json')
    assert boundary['first_interior_and_name_prompt_visually_verified']
    assert boundary['inspected_after_runtime_closure'] and not boundary['hardware_freeze_cause_established']
    movie = load(ROOT/'reports/input/wp1411-owner-movie-review-v1.json')
    for report in (review, boundary, movie):
        for path, expected in report['checked_files_sha256'].items(): read(path, expected)
    derivation = load(ROOT/'reports/input/wp1411-loader-derivation-v1.json')
    for row in derivation['derivations']:
        text = read(ROOT/row['source'], row['source_sha256']).decode().replace('\r\n', '\n')
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'], change['new'])
        assert read(ROOT/row['output'], row['output_sha256']) == text.encode()
    for name in ('docs/wp1411-new-game-loader.md', 'reports/input/wp1411-loader-mono-session-v1.out',
                 'reports/hardware/wp1400-new-game-loading-stall-0001/assessment.json',
                 'docs/wp1400-new-game-hardware-stall.md'):
        read(ROOT/name)
    read(__file__)
    result = dict(work_package='WP-1411', closed_loader_observation_verified=True,
        runtime_session_id=closure['session_id'], runtime_exit_code=closure['exit_code'],
        eboot_sha256=review['eboot_sha256'], scoped_checks_passed=62,
        first_interior_and_name_prompt_visually_verified=True, new_game_dispatch_seconds=review['new_game_dispatch_seconds'],
        before_first_interior_seconds=boundary['before_first_interior_seconds'],
        first_interior_scope_seconds=boundary['first_interior_scope_seconds'],
        object_detail_limited=True, generic_session_completion_verified=False,
        full_chargen_complete=False, physical_ps3_tested=False, hardware_freeze_resolved=False,
        startup_delay_root_cause_established=False, hardware_package_changed=False,
        latest_hardware_package='WP1410 v2.51', intro_movie_resource_missing=True,
        intro_movie_playback_verified=False, full_goal_complete=False,
        files_rehashed=len(checked), checked_files_sha256=checked)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(f'WP1411_SEALED checks=62 files={len(checked)} hardware_package_changed=0')


if __name__ == '__main__': main()
