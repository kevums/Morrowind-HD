#!/usr/bin/env python3
"""Inspect CLOSED ordinary New Game evidence and the new durable checkpoints."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from PIL import Image
from assess_map_menu_wp1355 import records
from analyze_ps3_stereo_ppm import read_p6
from write_ps3_pregame_display_record_wp1209 import validate_record

STAGES = [
    'menu_sound_begin','menu_sound_end','menu_remove_begin','menu_remove_end',
    'cleanup_begin','cleanup_end','set_new_game_begin','chargen_disallow_begin',
    'chargen_disallow_end','chargen_construct_begin','chargen_construct_end',
    'chargen_stats_begin','chargen_stats_end','set_new_game_end','startup_add_begin',
    'startup_add_end','player_setup_begin','player_setup_end','player_render_end',
    'camera_reset_end','weather_reset_end','lua_new_game_begin','lua_new_game_end',
    'initial_cell_begin','startup_scripts_begin','startup_scripts_end','initial_cell_end',
    'video_stop_music_begin','video_stop_music_end','video_play_begin','video_play_end',
    'video_section_end','window_player_update_begin','window_player_update_end',
    'world_start_complete','world_start_return','lua_game_loaded_begin','lua_game_loaded_end',
    'new_game_complete','menu_dispatch_return',
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--png', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists() and not args.png.exists()
    evidence = args.evidence.resolve(strict=True)
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        data = path.read_bytes()
        value = hashlib.sha256(data).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return data

    def read(name, binary=False):
        data = watch(evidence/name)
        return data if binary else data.decode('utf-8-sig')

    audit = json.loads(read('post-run-payload-audit.json'))
    assert audit['selected_rpcs3_stopped'] and audit['passed']
    assert audit['payload_count'] == 398 and audit['owner_count'] == 6
    scoped = json.loads(read('wp1385-new-game-result.json'))
    base = json.loads(read('result.json'))
    failures = [k for k, v in scoped['checks'].items() if not v]
    assert failures == ['controller_helper_completed'], failures
    assert not scoped['passed'] and len(scoped['checks']) == 50
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    assert base['fatal_lines'] == base['cell_enomem_lines'] == 0
    native = json.loads(read('native-audit.json'))
    hardware = json.loads(read('hardware-stage-identity.json'))
    boot = json.loads(read('boot-isolation.json'))
    assert native['verification_passed'] and native['work_package'] == 'WP-1383'
    assert native['native_identity_sha256'] == hardware['native_identity_sha256'] == boot['native_identity_sha256']
    assert hardware['eboot_sha256'] == scoped['eboot_sha256'] == base['eboot_sha256']
    inputs = json.loads(watch(args.inputs))
    for p, h in inputs.items(): watch(p, h)
    root = Path(__file__).resolve().parents[1]
    for copy_name, source in (
        ('executed-runner.ps1','scripts/run-controller-new-game-rpcs3-wp1385.ps1'),
        ('executed-helper.py','scripts/wp1373-vgamepad-ui.py'),
        ('executed-base-runner.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1')):
        assert read(copy_name, True) == watch(root/source)
    runner = read('executed-base-runner.ps1')
    loop = runner.split('while (-not $process.HasExited',1)[1].split('$timedOut =',1)[0]
    assert not re.search(r'Get-Content|ReadAll|ReadToEnd|OpenRead', loop)
    config = read('effective-config.yml')
    assert re.search(r'^  Resolution: 1280x720\r?$',config,re.M)
    selection = read('selected-INPUTCFG',True); validate_record(selection)
    assert selection[8:12] == bytes((0,21,1,64))
    read('selected-PARAM.SFO',True)
    tty = read('TTY.log'); read('RPCS3.log')
    helper = read('vgamepad.out'); read('vgamepad.err')
    assert 'WP1373_VGAMEPAD_DONE bootstrap=0 commands=8 captured=1 finished=1' in helper
    commands = []
    receipts = []
    for sequence in range(1, 9):
        raw_command = read(f'commands/{sequence:04d}.json', True)
        command = json.loads(raw_command)
        receipt = json.loads(read(f'commands/{sequence:04d}.done.json'))
        assert command['sequence'] == receipt['sequence'] == sequence
        assert command['kind'] == receipt['kind']
        assert receipt['command_sha256'] == hashlib.sha256(raw_command).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read'] and command['note']
        assert receipt['duration_ms'] == command.get('duration_ms', 0)
        commands.append(command)
        receipts.append(receipt)
    assert len(list((evidence/'commands').glob('*.json'))) == 16
    assert [c['kind'] for c in commands] == ['button']*6 + ['capture','finish']
    actions = [c['button'] for c in commands[:6]]
    assert actions == ['a','a','start','a','a','a']
    assert [c['duration_ms'] for c in commands[:6]] == [500,200,200,250,1200,1200]
    assert commands[4]['note'] == 'Retry visible name confirmation after shorter press left dialog open'
    assert commands[5]['note'] == 'Dismiss observed movement tutorial with longer Cross pulse'
    helper_receipts = [json.loads(line.split(' ',1)[1]) for line in helper.splitlines() if line.startswith('WP1373_COMMAND_DONE ')]
    assert receipts == helper_receipts
    assert [r['elapsed_seconds'] for r in receipts] == sorted(r['elapsed_seconds'] for r in receipts)
    progress = records(read('openmw_ps3_w1375_new_game_trace.txt'),'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert progress == records(tty,'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert [int(r['sequence']) for r in progress] == list(range(1,41))
    assert [r['stage'] for r in progress] == STAGES
    times = [int(r['sampled_us']) for r in progress]
    assert times == sorted(times) and times[0] > 0
    intervals = [dict(before=progress[i-1]['stage'],after=progress[i]['stage'],
        elapsed_seconds=(times[i]-times[i-1])/1000000) for i in range(1,len(times))]
    names = records(tty,'OPENMW_PS3_WP1054_CHARGEN')
    assert [r.get('bytes') for r in names if r.get('stage') == 'name_committed'] == ['1']
    assert [r.get('creation_stage') for r in names if r.get('stage') == 'name_stage_advanced'] == ['1']
    assert 'OSK_AUTOCOMMIT' not in tty and 'CHARGEN_COMPLETION_ACTION' not in tty
    waits = records(read('openmw_ps3_w1372_rsx_wait_trace.txt'),'OPENMW_PS3_RSX_WAIT')
    gpu = records(read('openmw_ps3_w1374_gpu_progress.txt'),'OPENMW_PS3_FIRST_FRAME_GPU')
    assert any(r['event']=='flip_complete' and r['queued_value']==r['command_observed']==r['backend_observed'] for r in gpu)
    stem = 'openmw_ps3_wp1182_post_chargen_visible_ui_'
    read(stem+'readback_ready.txt')
    markers = records(read(stem+'readback.txt'),'OPENMW_PS3_NATIVE_WORLD_READBACK')
    assert len(markers) == 1 and markers[0]['image_written'] == '1'
    raw = read(stem+'frame.ppm',True)
    width,height,pixels = read_p6(evidence/(stem+'frame.ppm'))
    assert (width,height) == (1280,720) and len(raw) == int(markers[0]['image_bytes'])
    fnv = 1469598103934665603
    for byte in pixels: fnv = ((fnv ^ byte)*1099511628211) & 0xffffffffffffffff
    assert f'{fnv:016x}' == markers[0]['image_hash']
    args.png.parent.mkdir(parents=True,exist_ok=True)
    Image.frombytes('RGB',(width,height),pixels).save(args.png)
    with Image.open(args.png) as im:
        assert im.mode=='RGB' and im.size==(width,height) and im.tobytes()==pixels
    missing_movie = bool(re.search(r'Failed to open video:.*new_game.webm',tty))
    watch(__file__)
    result = dict(work_package='WP-1385',evidence=str(evidence),closed_and_audited=True,
        scoped_runtime_checks_passed=True,original_runner_passed=scoped['passed'],original_failed_checks=failures,
        original_checks_passed=49,helper_completion_rechecked=True,observed_retry_included=True,
        helper_command_count=8,original_runner_result_preserved=True,
        review_note='Original helper-count check expected seven commands. One observed name-confirm retry made eight; all receipts and helper completion are verified here.',
        generic_session_gate_passed=base['passed'],eboot_sha256=base['eboot_sha256'],
        elapsed_seconds=base['elapsed_seconds'],new_game_progress=progress,
        new_game_dispatch_seconds=(times[-1]-times[0])/1000000,checkpoint_intervals=intervals,
        durable_and_stdout_progress_match=True,ordinary_new_game_dispatch_complete=True,
        name_entry_verified=True,controller_actions=actions,controller_commands=commands,controller_receipts=receipts,no_internal_chargen_automation=True,
        wait_trace=waits,gpu_progress=gpu,first_flip_completed=True,
        stall_observations=sum(r['phase']=='stalled' for r in waits),
        resumed_observations=sum(r['phase']=='resumed' for r in waits),
        intro_movie_resource_missing=missing_movie,intro_movie_playback_validated=False,
        frame_marker=markers[0],pixel_fnv_verified=True,lossless_conversion_verified=True,
        png=str(args.png.resolve()),png_sha256=hashlib.sha256(watch(args.png)).hexdigest(),
        framebuffer_inspected=False,full_chargen_complete=False,physical_ps3_evidence=False,
        hardware_freeze_resolved=False,production_baseline_promoted=False,checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k not in ('checked_files_sha256','new_game_progress','gpu_progress','wait_trace','checkpoint_intervals')},indent=2))


if __name__ == '__main__':
    main()
