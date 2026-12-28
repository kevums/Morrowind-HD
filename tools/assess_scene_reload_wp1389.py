"""Review two CLOSED ordinary load/reload runs without changing original gates."""
import hashlib
import json
from pathlib import Path
import re
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CHECKED = {}
STEM = 'openmw_ps3_wp1182_post_chargen_visible_ui_'
SAVE = 'Day_2___17_Last_Seed_3_p_m_.omwsave'
STAGES = ['begin', 'cells_unloaded', 'native_cache_cleared', 'terrain_views_cleared',
          'unrefs_drained', 'resource_caches_cleared', 'allocator_trimmed']


def watch(path, expected=None):
    path = Path(path).resolve()
    raw = path.read_bytes()
    value = hashlib.sha256(raw).hexdigest()
    if expected is not None:
        assert value == expected, str(path)
    CHECKED[str(path)] = value
    return raw


def obj(path):
    return json.loads(watch(path))


def records(lines, marker):
    result = []
    for line_number, line in enumerate(lines, 1):
        if marker + ' schema=' in line:
            result.append(dict(line=line_number, text=line,
                               fields=dict(re.findall(r'(\w+)=([^ ]+)', line))))
    return result


def residency(rows):
    return dict(count=len(rows), blocked=sum(int(r['fields']['memory_blocked']) for r in rows),
                activated=sum(int(r['fields']['activated']) for r in rows),
                first=rows[0], last=rows[-1])


def main():
    frozen = obj(ROOT/'reports/input/wp1389-reload-inputs-v1.json')
    for path, expected in frozen.items():
        watch(path, expected)
    assert len(frozen) == 27
    derivation = obj(ROOT/'reports/input/wp1389-reload-tool-derivation.json')
    for row in derivation['derivations']:
        text = watch(ROOT/row['source'], row['source_sha256']).decode().replace('\r\n', '\n')
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'], change['new'])
        assert text.encode() == watch(ROOT/row['output'], row['output_sha256'])
    assert len(derivation['derivations']) == 5
    roles = {}
    signatures = []
    for role in ('control', 'candidate'):
        directory = ROOT/f'reports/runtime/wp1389-reload-{role}-0001'
        runtime = ROOT/f'artifacts/diagnostics/wp1389-reload-{role}-live-0001'
        stage = ROOT/f'artifacts/diagnostics/wp1389-reload-{role}-payload-v1'
        base = obj(directory/'result.json')
        original = obj(directory/'wp1389-reload-result.json')
        identity = obj(directory/'hardware-stage-identity.json')
        host = obj(directory/'host-runtime-pid.json')
        assert base['host_observation_completed'] and not base['live_guest_log_reads']
        assert base['process_alive_after_grace'] and not base['timed_out']
        assert not base['passed'] and not original['passed']
        assert not base['session_ready'] and not base['session_finished']
        assert original['base_runner_exit_code'] == 1
        failures = [key for key, value in original['checks'].items() if not value]
        assert failures == ['menu_layout']
        assert len(original['checks']) == 49
        assert not original['movement_requested']
        assert not original['physical_ps3_evidence']
        assert not original['gameplay_validated'] and not original['visual_reload_verified']
        assert original['eboot_sha256'] == base['eboot_sha256'] == identity['eboot_sha256']
        watch(runtime/'stage/USRDIR/EBOOT.BIN', identity['eboot_sha256'])
        watch(directory/'executed-runner.ps1',
              CHECKED[str(ROOT/f'scripts/run-save-reload-rpcs3-wp1389-{role}.ps1')])
        watch(directory/'executed-helper.py', CHECKED[str(ROOT/'scripts/wp1389-vgamepad-ui.py')])
        watch(directory/'executed-base-runner.ps1',
              CHECKED[str(ROOT/'scripts/run-game-shell-rpcs3-wp1387.ps1')])
        audit = obj(directory/'post-run-payload-audit.json')
        assert audit['selected_rpcs3_stopped'] and audit['passed']
        assert len(audit['payloads']) == 398 and len(audit['owner_files']) == 6
        for row in audit['payloads']:
            assert row['passed']
            watch(stage/'stage'/row['path'], row['package_sha256'])
            watch(runtime/'stage'/row['path'], row['runtime_sha256'])
        for row in audit['owner_files']:
            assert row['passed']
            watch(ROOT.parent/'Morrowind/Data Files'/row['path'], row['actual_sha256'])
        watch(identity['save_fixture'], identity['save_fixture_sha256'])
        watch(runtime/'stage/USRDIR/userdata/openmw/saves/1'/SAVE, identity['save_fixture_sha256'])
        tty = watch(directory/'TTY.log').decode(errors='replace')
        lines = tty.splitlines()
        watch(directory/'RPCS3.log')
        assert not re.search(r'Failed to load saved game|Starting a new game|CHARGEN_COMPLETION_ACTION', tty)
        assert 'MENU_ACTION schema=1 phase=focus_seed name=loadgame' in tty
        assert 'MENU_ACTION schema=1 phase=focus_seed name=newgame' not in tty
        loads = [n for n, line in enumerate(lines, 1) if 'Reading save file '+SAVE in line]
        assert len(loads) == 2
        assert tty.count("Loading saved game 'Day 2 - 17 Last Seed 3 p.m.' for character '1'") == 2
        assert tty.count('MENU_ACTION schema=1 phase=click name=loadgame') == 2
        helper = watch(directory/'vgamepad.out').decode()
        assert 'WP1389_VGAMEPAD_DONE bootstrap=0 commands=12 captured=1 finished=1' in helper
        assert watch(directory/'vgamepad.err') == b''
        commands, receipts = [], []
        for sequence in range(1, 13):
            path = directory/f'commands/{sequence:04d}.json'
            command = obj(path)
            receipt = obj(directory/f'commands/{sequence:04d}.done.json')
            assert command['sequence'] == receipt['sequence'] == sequence
            assert receipt['command_sha256'] == CHECKED[str(path)]
            assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
            commands.append(command)
            receipts.append(receipt)
        signature = [{k: c[k] for k in ('kind', 'button', 'duration_ms') if k in c} for c in commands]
        signatures.append(signature)
        assert [c.get('button') for c in commands[:10]] == ['down', 'up', 'a', 'a', 'start', 'a', 'a', 'a', 'lb', 'b']
        assert all(c['duration_ms'] == 500 for c in commands[:10])
        assert [c['kind'] for c in commands[10:]] == ['capture', 'finish']
        assert receipts[-1]['elapsed_seconds']-receipts[-2]['elapsed_seconds'] >= 8
        assert receipts[4]['elapsed_seconds']-receipts[3]['elapsed_seconds'] >= 45
        assert receipts[8]['elapsed_seconds']-receipts[7]['elapsed_seconds'] >= 45
        capture_paths = sorted(directory.glob('host-[0-9][0-9][0-9][0-9].json'))
        for path in capture_paths:
            capture = obj(path)
            assert capture['pid'] == host['pid']
            assert capture['host_identity_sha256'] == CHECKED[str(directory/'host-runtime-pid.json')]
            assert not capture['guest_log_read'] and not capture['guest_memory_read']
            watch(path.with_suffix('.png'), capture['png_sha256'])
        visual = obj(ROOT/f'reports/input/wp1389-{role}-visual-observations-v1.json')
        assert set(visual['observations']) <= {p.with_suffix('.png').name for p in capture_paths}
        frame_markers = records(watch(directory/(STEM+'readback.txt')).decode().splitlines(),
                                'OPENMW_PS3_NATIVE_WORLD_READBACK')
        assert len(frame_markers) == 1
        frame = frame_markers[0]['fields']
        raw = watch(directory/(STEM+'frame.ppm'))
        with Image.open(directory/(STEM+'frame.ppm')) as image:
            assert image.size == (1280, 720)
            pixels = image.tobytes()
        assert len(raw) == int(frame['image_bytes']) and frame['image_written'] == '1'
        fnv = 1469598103934665603
        for byte in pixels:
            fnv = ((fnv ^ byte)*1099511628211) & 0xffffffffffffffff
        assert f'{fnv:016x}' == frame['image_hash']
        with Image.open(directory/'native-frame.png') as image:
            assert image.size == (1280, 720) and image.tobytes() == pixels
        watch(directory/'native-frame.png')
        all_rows = records(lines, 'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE')
        before = [r for r in all_rows if loads[0] < r['line'] < loads[1]]
        after = [r for r in all_rows if r['line'] > loads[1]]
        assert before and after
        for row in all_rows:
            f = row['fields']
            assert (f['activation_radius'], f['retirement_radius']) == ('3072.0', '3584.0')
            assert (f['player_x'], f['player_y']) == ('-10198.942', '-71534.180')
        memory = records(lines, 'OPENMW_PS3_WP1388_SCENE_CLEAR_MEMORY')
        reclaim = records(lines, 'OPENMW_PS3_WP1388_SCENE_CLEAR_RECLAIM')
        if role == 'control':
            assert not memory and not reclaim
            assert all(r['fields']['memory_blocked'] == '1' and r['fields']['activated'] == '0' for r in after)
            assert not visual['nearby_buildings_after_second_load']
        else:
            assert [r['fields']['stage'] for r in memory] == STAGES
            assert all(loads[0] < r['line'] < loads[1] and r['fields']['query_result'] == '0' for r in memory)
            assert len(reclaim) == 1 and memory[-1]['line'] < reclaim[0]['line'] < loads[1]
            assert residency(after)['activated'] == residency(before)['activated'] == 118
            assert before[-1]['fields']['residents'] == after[-1]['fields']['residents'] == '126'
            assert visual['nearby_buildings_after_second_load']
        assert visual['nearby_buildings_after_first_load'] and visual['journal_persisted']
        roles[role] = dict(eboot_sha256=base['eboot_sha256'], elapsed_seconds=base['elapsed_seconds'],
            original_runner_passed=False, original_check_count=len(original['checks']),
            original_passed_checks=48, original_failed_checks=failures, generic_session_gate_passed=False,
            original_result_sha256=CHECKED[str(directory/'wp1389-reload-result.json')],
            load_lines=loads, first_load=residency(before), second_load=residency(after),
            memory_stages=memory, reclaim=reclaim, native_frame=frame, native_pixels_verified=True,
            payloads_verified=398, owner_files_verified=6, completed_commands=12,
            owned_window_captures=len(capture_paths), visuals=visual)
        # Hash remaining small/raw run records too; do not alter the original evidence.
        for path in directory.rglob('*'):
            if path.is_file() and str(path.resolve()) not in CHECKED:
                watch(path)
    assert signatures[0] == signatures[1]
    stages = roles['candidate']['memory_stages']
    start, end = stages[0]['fields'], stages[-1]['fields']
    delta = {key:int(end[key])-int(start[key]) for key in ('kernel_free','allocated','free','arena')}
    watch(__file__)
    result = dict(work_package='WP-1389', evidence_integrity_passed=True,
        original_run_gates_rewritten=False, frozen_inputs_verified=len(frozen), derived_tools_reconstructed=5,
        matching_controller_action_sequence=True, matching_settings=True,
        control_visual_reload_passed=False, candidate_targeted_visual_reload_passed=True,
        candidate_cleanup_memory_delta_bytes=delta, roles=roles,
        limitations=[
            'Original run-specific results remain failed: menu_layout expects New Game focus, but this save fixture correctly seeds Load.',
            'Inherited generic session gate remains false; original exit/result files are unchanged.',
            'The outer lease wrapper exited zero and does not propagate the nested runner failure; the JSON gates are authoritative.',
            'Wall-clock idle times differ. This is a functional comparison, not a frame-rate or load-time benchmark.',
            'Candidate still records a memory-blocked activation batch; full world residency is not proven.',
            'One load/reload cycle per image at one stationary exterior location; long chargen/save route not retested.',
            'No physical hardware, New Game, stereo, Move, map/menu performance or full-goal validation in this comparison.'],
        physical_ps3_evidence=False, hardware_freeze_resolved=False, hardware_package_promoted=False,
        full_goal_complete=False, checked_files_sha256=CHECKED)
    output = ROOT/'reports/input/wp1389-reload-comparison-v1.json'
    assert not output.exists(), 'Use a new review output version; never overwrite evidence'
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k not in ('checked_files_sha256','roles')},indent=2))
    print('WP1389_CLOSED_COMPARISON_VERIFIED files='+str(len(CHECKED)))


if __name__ == '__main__':
    main()
