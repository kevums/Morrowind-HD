#!/usr/bin/env python3
"""Audit a CLOSED diagnostic mono/FS/FP menu run, native pixels and wait checkpoints."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from PIL import Image
from analyze_ps3_stereo_ppm import read_p6
from assess_map_menu_wp1355 import records
from write_ps3_pregame_display_record_wp1209 import validate_record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--png', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists() and not args.png.exists()
    evidence = args.evidence.resolve(strict=True)
    checked = {}

    def read(name, binary=False):
        path = evidence / name
        data = path.read_bytes()
        checked[str(path)] = hashlib.sha256(data).hexdigest()
        return data if binary else data.decode('utf-8-sig')

    audit = json.loads(read('post-run-payload-audit.json'))
    assert audit['selected_rpcs3_stopped'] and audit['passed']
    assert audit['payload_count'] == 398 and audit['owner_count'] == 6
    scoped = json.loads(read('wp1374-first-frame-menu-result.json'))
    profile = scoped['display_profile']
    assert profile in (0, 2, 3)
    frame_packed = profile == 2
    failures = [key for key, value in scoped['checks'].items() if not value]
    assert not failures, failures
    base = json.loads(read('result.json'))
    hardware = json.loads(read('hardware-stage-identity.json'))
    native = json.loads(read('native-audit.json'))
    isolation = json.loads(read('boot-isolation.json'))
    assert native['verification_passed']
    assert native['native_identity_sha256'] == hardware['native_identity_sha256'] == isolation['native_identity_sha256']
    assert hardware['eboot_sha256'] == scoped['eboot_sha256'] == base['eboot_sha256']
    assert base['fatal_lines'] == base['cell_enomem_lines'] == 0
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    tty = read('TTY.log')
    read('RPCS3.log')
    config = read('effective-config.yml')
    assert re.search(r'^  3D Display Enabled: true\r?$', config, re.M)
    assert re.search(r'^  Resolution: 1280x720\r?$', config, re.M)
    selection = read('selected-INPUTCFG', True)
    validate_record(selection)
    assert selection[8:12] == bytes((profile << 2, 21, 1, 64))
    read('selected-PARAM.SFO', True)
    helper = read('vgamepad.out')
    assert 'WP1374_NATIVE_CAPTURE_REQUEST' in helper
    assert 'WP1374_VGAMEPAD_DONE capture=1 neutral=1' in helper
    read('vgamepad.err')
    read('executed-runner.ps1')
    read('executed-helper.py')
    runner = read('executed-base-runner.ps1')
    live_loop = runner.split('while (-not $process.HasExited', 1)[1].split('$timedOut =', 1)[0]
    assert not re.search(r'Get-Content|ReadAll|ReadToEnd|OpenRead', live_loop)
    stages = records(read('openmw_ps3_w1374_rsx_init_trace.txt'), 'OPENMW_PS3_RSX_INIT_STAGE')
    assert any(r.get('stage') == 'initialize' and r.get('phase') == 'complete' and r.get('value') == '1' for r in stages)
    if profile != 0:
        assert any(r.get('stage') == 'stereo_routing' and r.get('phase') == 'complete' and r.get('value') == '1' for r in stages)
    transition = read('openmw_ps3_w1374_video_transition_trace.txt')
    if (evidence/'openmw_ps3_w1374_video_confirmation_trace.txt').exists():
        read('openmw_ps3_w1374_video_confirmation_trace.txt')
    else:
        assert not frame_packed and 'phase=retained_adopted result=0' in transition
    waits = records(read('openmw_ps3_w1372_rsx_wait_trace.txt'), 'OPENMW_PS3_RSX_WAIT')
    assert (11 if frame_packed else 7) <= len(waits) <= 64
    assert [int(row['sequence']) for row in waits] == list(range(1, len(waits)+1))
    assert waits[0]['kind'] == 'initialize' and waits[0]['phase'] == 'begin'
    presentation = [row for row in waits if row['kind'] == 'present']
    assert [row['phase'] for row in presentation] == ['pace_begin', 'flip_begin',
        'flip_return', 'flush_begin', 'flush_complete', 'wait_flip_command_queued']
    assert all(row['display_profile'] == str(profile) and row['stereo_mode'] == {0: '0', 2: '1', 3: '2'}[profile]
        and row['resolution'] == ('0x81' if frame_packed else '0x02') and row['initialized'] == '1' for row in presentation)
    assert presentation[2]['observed'] == '0'
    configuration = [row for row in waits if row['kind'] == 'video']
    assert len(configuration) in ((4, 8) if frame_packed else (0, 4))
    for index in range(0, len(configuration), 4):
        assert [row['phase'] for row in configuration[index:index+4]] == [
            'idle_begin', 'idle_complete', 'configure_begin', 'configure_return']
        assert configuration[index+3]['observed'] == '0'
    assert 'Starting a new game' not in tty and 'OSK_AUTOCOMMIT' not in tty
    targets = records(tty, 'OPENMW_PS3_STEREO_TARGETS')
    if profile != 0:
        assert len(targets) == 1 and targets[0]['surface'] == ('1280x1470' if frame_packed else '1280x720') and targets[0]['eye'] == '1280x720'
        assert targets[0]['profile'] == str(profile) and targets[0]['mode'] == str(1 if frame_packed else 2)
    else:
        assert not targets
    progress = records(read('openmw_ps3_w1374_gpu_progress.txt'), 'OPENMW_PS3_FIRST_FRAME_GPU')
    assert 3 <= len(progress) <= 32
    assert [int(row['sequence']) for row in progress] == list(range(1, len(progress)+1))
    assert progress[0]['event'] == 'armed' and progress[-1]['event'] == 'flip_complete'
    assert all(row['active'] == row['labels_available'] == row['control_available'] == '1' for row in progress)
    assert all(row['snapshot_atomic'] == '0' for row in progress)
    assert progress[0]['command_observed'] == progress[0]['backend_observed'] == '0'
    queued = [row for row in progress if row['event'] == 'queued']
    expected_stages = [10, 30, 31, 50, 60] if profile == 0 else [10, 20, 21, 30, 31, 40, 41, 42, 43] + ([44] if frame_packed else []) + [50, 60]
    assert [int(row['queued_value']) & 255 for row in queued] == expected_stages
    assert [int(row['queued_count']) for row in queued] == list(range(1, len(queued)+1))
    assert all(int(row['queued_value']) >> 8 == int(row['queued_count']) for row in queued)
    assert progress[-1]['queued_value'] == progress[-1]['command_observed'] == progress[-1]['backend_observed'] == queued[-1]['queued_value']
    assert len(progress) == len(queued) + 2
    assert not any(row['phase'] in ('stalled', 'resumed') for row in waits)
    stem = 'openmw_ps3_wp1182_post_chargen_visible_ui_'
    markers = records(read(stem + 'readback.txt'), 'OPENMW_PS3_NATIVE_WORLD_READBACK')
    assert len(markers) == 1 and markers[0]['image_written'] == '1'
    ppm = read(stem + 'frame.ppm', True)
    width, height, pixels = read_p6(evidence / (stem + 'frame.ppm'))
    assert (width, height) == (1280, 1470 if frame_packed else 720) and len(ppm) == int(markers[0]['image_bytes'])
    fnv = 1469598103934665603
    for byte in pixels:
        fnv = ((fnv ^ byte) * 1099511628211) & 0xffffffffffffffff
    assert f'{fnv:016x}' == markers[0]['image_hash']
    left = pixels[:1280 * 720 * 3]
    gap = pixels[1280 * 720 * 3:1280 * 750 * 3]
    right = pixels[1280 * 750 * 3:]
    assert len(left) == 1280 * 720 * 3 and not any(gap) and any(left)
    if frame_packed:
        assert len(right) == len(left) and any(right)
    else:
        assert not gap and not right
    args.png.parent.mkdir(parents=True, exist_ok=True)
    Image.frombytes('RGB', (width, height), pixels).save(args.png)
    with Image.open(args.png) as converted:
        assert converted.mode == 'RGB' and converted.size == (width, height) and converted.tobytes() == pixels
    result = dict(work_package='WP-1374', evidence=str(evidence), closed_and_audited=True,
        scoped_log_checks_passed=True, generic_session_gate_passed=base['passed'],
        eboot_sha256=base['eboot_sha256'], elapsed_seconds=base['elapsed_seconds'],
        display_profile=profile, saved_selection_verified=True, source_profile_preserved=True,
        wait_trace=waits, first_presentation_checkpoints_verified=True,
        video_configuration_checkpoints_verified=True,
        stall_observations=sum(row['phase'] == 'stalled' for row in waits),
        resumed_observations=sum(row['phase'] == 'resumed' for row in waits),
        gpu_progress=progress, gpu_progress_verified=True, first_flip_completed=True,
        gpu_milestone_stages=expected_stages, right_eye_native_capture=False,
        stereo_targets=targets, frame_marker=markers[0], pixel_fnv_verified=True,
        blanking_rows=30 if frame_packed else 0, blanking_all_black=not any(gap),
        identical_fixed_menu_eyes=left == right if frame_packed else None,
        left_eye_sha256=hashlib.sha256(left).hexdigest(),
        right_eye_sha256=hashlib.sha256(right).hexdigest() if frame_packed else None,
        png=str(args.png.resolve()), png_sha256=hashlib.sha256(args.png.read_bytes()).hexdigest(),
        lossless_conversion_verified=True, framebuffer_inspected=False,
        physical_ps3_evidence=False, hardware_freeze_resolved=False,
        gameplay_or_new_game_accepted=False, checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print(json.dumps({k: v for k, v in result.items() if k != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
