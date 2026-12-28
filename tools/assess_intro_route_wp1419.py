"""Preserve the failed full-intro gate and assess the completed ordinary route."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from assess_map_menu_wp1355 import records

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / 'reports/runtime/wp1419-intro-route-0001'
LIVE = ROOT / 'artifacts/diagnostics/wp1419-intro-route-live-0001'


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(
        ['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    target = ROOT / 'reports/input/wp1419-route-assessment-v1.json'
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

    review = load(ROOT / 'reports/input/wp1419-intro-route-review-v1.json')
    for path, digest in review['checked_files_sha256'].items():
        read(path, digest)
    assert not review['passed']
    assert [key for key, value in review['checks'].items() if not value] == ['full_intro_duration']
    assert review['original_runner_failed_checks'] == ['ordinary_name_committed', 'review_accepted']
    assert not review['corrected_failed_checks']
    closure = load(E / 'host-closure.json')
    assert closure['exit_code'] == 1 and closure['owned_processes_stopped']

    assert len(review['saves']) == 1
    saved = review['saves'][0]['summary']
    metadata = saved['metadata']
    assert metadata['name'] == '1' and metadata['level'] == 1
    assert metadata['cell'] == 'Seyda Neen'
    assert metadata['dependencies'] == [
        'builtin.omwscripts', 'Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm']
    assert saved['chargen_state'] == -1.0
    assert saved['record_counts']['JOUR'] == 4 and saved['record_counts']['QUES'] == 1
    assert metadata['screenshot_bytes'] == 55099

    tty = read(E / 'TTY.log').decode('utf-8-sig')
    memory = records(tty, 'OPENMW_PS3_SAVE_PREVIEW_MEMORY')
    assert [(row['phase'], row['admitted']) for row in memory] == [
        ('capture', '1'), ('encode', '1'), ('decode', '0')]
    decode = memory[-1]
    available, reserve, additional = (int(decode[key]) for key in ('kernel_free', 'reserve', 'additional'))
    assert (available, reserve, additional) == (8757248, 8388608, 1048576)
    assert available < reserve + additional

    progress = records(tty, 'OPENMW_PS3_NEW_GAME_PROGRESS')
    times = {row['stage']: int(row['sampled_us']) for row in progress}
    # Approximate UTC using the adjacent native menu timestamp; filesystem times
    # describe command publication, not exact guest input delivery.
    clock = re.search(r'\[(\d\d:\d\d:\d\d\.\d+) W\] OPENMW_PS3_MENU_ACTION schema=1 phase=click name=newgame', tty)
    assert clock
    anchor = datetime.fromisoformat('2026-09-22T' + clock[1] + '+00:00')
    begin = anchor + timedelta(microseconds=times['video_play_begin'] - times['menu_sound_begin'])
    end = anchor + timedelta(microseconds=times['video_play_end'] - times['menu_sound_begin'])
    command_path = LIVE / 'commands/0002.json'
    command = json.loads(read(command_path))
    assert command['kind'] == 'button' and command['button'] == 'a' and command['duration_ms'] == 1000
    published = datetime.fromtimestamp(command_path.stat().st_mtime, timezone.utc)
    assert begin < published < end

    prior = load(ROOT / 'reports/input/wp1417-completion-v1.json')
    assert prior['ordinary_new_game_full_intro_passed']
    assert prior['eboot_sha256'] == review['eboot_sha256']
    package = load(ROOT / 'reports/input/wp1418-completion-v1.json')
    assert package['eboot_sha256'] == review['eboot_sha256']
    read(package['final_package'], package['final_package_sha256'])

    result = dict(
        work_package='WP-1419', all_owned_sessions_closed=True,
        original_runner_exit_code=closure['exit_code'], original_runner_passed=False,
        original_full_intro_review_passed=False, original_results_preserved=True,
        ordinary_character_creation_release_save_reload_passed=True,
        fresh_save_metadata_verified=True, native_final_frame_verified=True,
        saved_thumbnail_valid=True, load_menu_thumbnail_display_passed=False,
        thumbnail_decode_memory=dict(kernel_free=available, reserve=reserve,
            additional=additional, shortfall=reserve + additional - available,
            action='Preview decode declined; reserve remains unchanged.'),
        full_intro_in_this_route_verified=False,
        video_play_seconds=review['video_play_seconds'],
        input_overlap=dict(command=command, published_utc=published.isoformat(),
            estimated_movie_begin_utc=begin.isoformat(), estimated_movie_end_utc=end.isoformat(),
            inference='The second Cross command overlaps movie playback and is consistent with an unintended skip. Exact guest skip delivery is not separately instrumented.'),
        prior_separate_full_intro_seconds=prior['full_intro_seconds'],
        no_new_native_code=True, hardware_package_changed=False,
        hardware_package=package['final_package'], hardware_package_sha256=package['final_package_sha256'],
        eboot_sha256=review['eboot_sha256'],
        limitations=['Full intro plus released-character route in one uninterrupted run is not established.',
            'Exterior objects appeared late after first leaving the ship.',
            'The minimap remains mostly dark; map rendering is not accepted.',
            'Several tutorials still contain mouse wording under controller input.',
            'Time Played formatting logged two ICU missing-resource errors.',
            'Physical PS3 freeze resolution, stereo, FPS, audible output and A/V sync remain unverified.'],
        full_goal_complete=False, checked_files_sha256=checked)
    target.write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print(json.dumps({key: value for key, value in result.items() if key != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
