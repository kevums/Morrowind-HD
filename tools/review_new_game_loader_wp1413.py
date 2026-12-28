"""Inspect only closed New Game evidence and attribute sampled first-interior delays."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from PIL import Image
from analyze_ps3_stereo_ppm import read_p6
from assess_map_menu_wp1355 import records
from assess_new_game_progress_wp1375 import STAGES
from write_ps3_pregame_display_record_wp1209 import validate_record

ROOT = Path(__file__).resolve().parents[1]
EBOOT = '38f80c4e39208563b011ed886bc1de26845bdf1522f6e9c547f3e48d698317d5'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    evidence = args.evidence.resolve(strict=True)
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        value = hashlib.sha256(raw).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return raw

    def load(name): return json.loads(watch(evidence/name))
    def text(name): return watch(evidence/name).decode('utf-8-sig')

    closure = load('host-closure.json')
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
    assert not closure['rpcs3_running'] and closure['guest_logs_read_only_after_exit']
    base = load('result.json'); scoped = load('wp1413-new-game-loader-result.json')
    audit = load('post-run-payload-audit.json')
    assert audit['selected_rpcs3_stopped'] and audit['passed']
    assert (audit['payload_count'], audit['owner_count']) == (398, 6)
    assert base['eboot_sha256'] == scoped['eboot_sha256'] == EBOOT
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    hardware = load('hardware-stage-identity.json'); native = load('native-audit.json'); boot = load('boot-isolation.json')
    assert hardware['eboot_sha256'] == EBOOT and hardware['version'] == '02.51'
    assert native['verification_passed'] and native['work_package'] == 'WP-1413'
    assert native['native_identity_sha256'] == hardware['native_identity_sha256'] == boot['native_identity_sha256']
    frozen = json.loads(watch(ROOT/'reports/input/wp1413-loader-inputs-v1.json'))
    for path, value in frozen.items(): watch(path, value)
    for copy, source in (('executed-runner.ps1', 'scripts/run-startup-ref-cache-rpcs3-wp1413.ps1'),
                         ('executed-helper.py', 'scripts/wp1413-new-game-pad.py'),
                         ('executed-base-runner.ps1', 'scripts/run-game-shell-rpcs3-wp1370.ps1')):
        assert watch(evidence/copy) == watch(ROOT/source)
    loop = text('executed-base-runner.ps1').split('while (-not $process.HasExited', 1)[1].split('$timedOut =', 1)[0]
    assert not re.search(r'Get-Content|ReadAll|ReadToEnd|OpenRead', loop)
    selection = watch(evidence/'selected-INPUTCFG'); validate_record(selection)
    assert selection[8:12] == bytes((0, 21, 1, 64))
    watch(evidence/'selected-PARAM.SFO'); text('effective-config.yml')
    schedule = json.loads(watch(ROOT/'tests/fixtures/wp1413-new-game-loader-sequence.json'))
    commands = []
    anchor = load('commands/host-anchor.json')
    assert anchor['host_identity_sha256'] == hashlib.sha256(watch(evidence/'host-runtime-pid.json')).hexdigest()
    for index, planned in enumerate(schedule, 1):
        raw = watch(evidence/f'commands/{index:04d}.json')
        command = json.loads(raw); receipt = load(f'commands/{index:04d}.done.json')
        assert command == dict(sequence=index, **planned)
        assert receipt['command_sha256'] == hashlib.sha256(raw).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        commands.append(receipt)
    tty = text('TTY.log'); text('RPCS3.log')
    helper = text('vgamepad.out'); helper_error = text('vgamepad.err')
    progress = records(text('openmw_ps3_w1375_new_game_trace.txt'), 'OPENMW_PS3_NEW_GAME_PROGRESS')
    cells = records(text('openmw_ps3_w1402_cell_load_trace.txt'), 'OPENMW_PS3_CELL_LOAD')
    for rows in (progress, cells):
        assert [int(r['sequence']) for r in rows] == list(range(1, len(rows)+1))
        times = [int(r['sampled_us']) for r in rows]
        assert times == sorted(times) and all(t > 0 for t in times)
    assert progress == records(tty, 'OPENMW_PS3_NEW_GAME_PROGRESS')

    def intervals(rows):
        return [dict(before=a['stage'], after=b['stage'], before_sequence=int(a['sequence']),
            after_sequence=int(b['sequence']), pass_name=b.get('pass'), object=b.get('object'),
            elapsed_seconds=(int(b['sampled_us'])-int(a['sampled_us']))/1e6)
            for a, b in zip(rows, rows[1:])]

    cell_intervals = intervals(cells); progress_intervals = intervals(progress)
    phase_pairs = {}
    for name in ('interior_lookup', 'loading_scope', 'navigator_guard', 'progress_range',
                 'load_cell', 'collect_objects', 'rendering_pass', 'physics_pass', 'render_cell',
                 'ui_add_cell', 'preloader_notify', 'navigator_release', 'player_cell', 'window_cell'):
        begins = [r for r in cells if r['stage'] == name+'_begin']
        ends = [r for r in cells if r['stage'] == name+('_ready' if name == 'loading_scope' else '_end')]
        assert len(begins) <= 1 and len(ends) <= 1
        if begins and ends:
            assert int(ends[0]['sequence']) > int(begins[0]['sequence'])
            phase_pairs[name] = (int(ends[0]['sampled_us'])-int(begins[0]['sampled_us']))/1e6
    objects, pending, incomplete = [], {}, []
    for row in cells:
        if row['pass'] == 'none' or row['stage'] not in ('begin', 'object_return', 'progress_return'): continue
        key = (row['pass'], int(row['index']))
        if row['stage'] == 'begin':
            assert key not in pending
            pending[key] = [row]
        elif key in pending:
            pending[key].append(row)
            if row['stage'] == 'progress_return':
                entries = pending.pop(key)
                assert [r['stage'] for r in entries] == ['begin', 'object_return', 'progress_return']
                a, b, c = entries
                assert a['object'] == b['object'] == c['object']
                objects.append(dict(pass_name=key[0], index=key[1], object=a['object'],
                    insertion_seconds=(int(b['sampled_us'])-int(a['sampled_us']))/1e6,
                    progress_seconds=(int(c['sampled_us'])-int(b['sampled_us']))/1e6))
        else: raise AssertionError(('Unpaired object checkpoint', row))
    incomplete = list(pending.values())
    summaries = {name: dict(objects=len(rows), insertion_seconds=sum(r['insertion_seconds'] for r in rows),
                           progress_seconds=sum(r['progress_seconds'] for r in rows))
                 for name in ('rendering', 'physics') if (rows := [r for r in objects if r['pass_name'] == name])}
    waits = records(text('openmw_ps3_w1372_rsx_wait_trace.txt'), 'OPENMW_PS3_RSX_WAIT')
    gpu = records(text('openmw_ps3_w1374_gpu_progress.txt'), 'OPENMW_PS3_FIRST_FRAME_GPU')
    stem = 'openmw_ps3_wp1182_post_chargen_visible_ui_'
    markers = records(text(stem+'readback.txt'), 'OPENMW_PS3_NATIVE_WORLD_READBACK')
    assert len(markers) == 1 and markers[0]['image_written'] == '1'
    raw = watch(evidence/(stem+'frame.ppm'))
    width, height, pixels = read_p6(evidence/(stem+'frame.ppm'))
    assert (width, height) == (1280, 720) and len(raw) == int(markers[0]['image_bytes'])
    fnv = 1469598103934665603
    for byte in pixels: fnv = ((fnv ^ byte)*1099511628211) & 0xffffffffffffffff
    assert f'{fnv:016x}' == markers[0]['image_hash']
    png = evidence/(stem+'frame.verified.png')
    assert not png.exists()
    Image.frombytes('RGB', (width, height), pixels).save(png)
    with Image.open(png) as image: assert image.tobytes() == pixels and image.mode == 'RGB'
    watch(png)
    checks = dict(scoped['checks'])
    stages = [r['stage'] for r in cells]
    checks.update(new_game_checkpoints_complete=[r['stage'] for r in progress] == STAGES,
        one_first_interior=stages.count('interior_begin') == stages.count('interior_body_complete') == stages.count('interior_scope_exit') == 1,
        bounded_cell_trace=len(cells) < 2048 and 'record_limit' not in stages,
        no_lost_cell_trace_records=bool(cells) and all(r['lost'] == '0' for r in cells),
        complete_traced_objects=not incomplete, three_scheduled_commands=len(commands) == 3,
        schedule_honored=all(0 <= r['started_seconds']-r['scheduled_seconds'] < 2 for r in commands),
        helper_clean=not helper_error and 'WP1413_TIMED_PAD_DONE commands=3 finished=1 guest_reads=0' in helper,
        first_flip_completed=any(r['event'] == 'flip_complete' and r['queued_value'] == r['command_observed'] == r['backend_observed'] for r in gpu),
        no_automatic_chargen='OSK_AUTOCOMMIT' not in tty and 'CHARGEN_COMPLETION_ACTION' not in tty,
        native_pixels_verified=True)
    valid_memory = [r for r in cells if r['memory_result'] == '0']
    watch(__file__)
    result = dict(work_package='WP-1413', evidence=str(evidence), closed_and_audited=True,
        eboot_sha256=EBOOT, elapsed_seconds=base['elapsed_seconds'], checks=checks,
        scoped_checks_passed=all(checks.values()), failed_checks=[k for k, v in checks.items() if not v],
        generic_session_gate_passed=base['passed'], commands=commands,
        new_game_progress=progress, checkpoint_intervals=progress_intervals,
        new_game_dispatch_seconds=(int(progress[-1]['sampled_us'])-int(progress[0]['sampled_us']))/1e6 if progress else None,
        cell_records=cells, cell_phase_seconds=phase_pairs, cell_checkpoint_intervals=cell_intervals,
        largest_cell_checkpoint_intervals=sorted(cell_intervals, key=lambda r: -r['elapsed_seconds'])[:20],
        object_timings=objects, object_summary=summaries, incomplete_objects=incomplete,
        object_detail_limited='object_detail_limit' in stages,
        kernel_free_min=min(int(r['kernel_free']) for r in valid_memory) if valid_memory else None,
        libc_free_min=min(int(r['free']) for r in cells) if cells else None,
        allocator_peak=max(int(r['allocated']) for r in cells) if cells else None,
        wait_trace=waits, stall_observations=sum(r['phase'] == 'stalled' for r in waits),
        gpu_progress=gpu, png=str(png), png_sha256=checked[str(png)], native_pixels_verified=True,
        framebuffer_visually_inspected=False, name_entry_verified=False, full_chargen_complete=False,
        intro_movie_resource_missing=bool(re.search(r'Failed to open video:.*new_game.webm', tty)),
        intro_movie_playback_verified=False, physical_ps3_evidence=False, hardware_freeze_resolved=False,
        timing_scope='Sampled emulator wall intervals including diagnostic IO; nested phase durations overlap.',
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({k: result[k] for k in ('scoped_checks_passed', 'failed_checks', 'new_game_dispatch_seconds',
        'cell_phase_seconds', 'object_summary', 'kernel_free_min', 'libc_free_min', 'allocator_peak',
        'stall_observations', 'intro_movie_resource_missing', 'png')}, indent=2))


if __name__ == '__main__': main()
