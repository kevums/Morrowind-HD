"""Review closed timed-menu evidence, preserving missing samples and visual limits."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import statistics

from PIL import Image
from analyze_ps3_stereo_ppm import read_p6
from assess_map_menu_wp1355 import records
from write_ps3_pregame_display_record_wp1209 import validate_record

ROOT = Path(__file__).resolve().parents[1]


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

    def read(name): return watch(evidence/name).decode('utf-8-sig')

    closure = json.loads(read('host-closure.json'))
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
    assert not closure['rpcs3_running'] and closure['guest_logs_read_only_after_exit']
    scoped = json.loads(read('wp1409-static-runtime-result.json'))
    base = json.loads(read('result.json'))
    audit = json.loads(read('post-run-payload-audit.json'))
    fixture = json.loads(read('fixture-stage-identity.json'))
    assert fixture['diagnostic_ai_toggle_requested'] and not fixture['distributable']
    startup = ROOT/'tests/fixtures/wp1409-static-actors-dagger.txt'
    assert hashlib.sha256(watch(startup)).hexdigest() == fixture['startup_sha256']
    assert watch(startup).startswith(b'ToggleAI\n')
    role = fixture['role']
    assert role in ('control', 'candidate')
    assert (audit['payload_count'], audit['owner_count']) == (402, 6) and audit['selected_rpcs3_stopped']
    frozen = json.loads(watch(ROOT/'reports/input/wp1409-static-inputs-v1.json'))
    for path, value in frozen.items(): watch(path, value)
    for copy, original in (
        ('executed-runner.ps1', f'scripts/run-static-uniform-{role}-rpcs3-wp1409.ps1'),
        ('executed-helper.py', 'scripts/wp1407-timed-ui-pad-stereo.py'),
        ('executed-base-runner.ps1', 'scripts/run-game-shell-rpcs3-wp1370.ps1')):
        assert watch(evidence/copy) == watch(ROOT/original)
    loop = read('executed-base-runner.ps1').split('while (-not $process.HasExited', 1)[1].split('$timedOut =', 1)[0]
    assert not re.search(r'Get-Content|ReadAll|ReadToEnd|OpenRead', loop)
    native = json.loads(read('native-audit.json')); boot = json.loads(read('boot-isolation.json'))
    assert native['verification_passed'] and native['native_identity_sha256'] == boot['native_identity_sha256'] == fixture['native_identity_sha256']
    expected = {'control': 'b411f0191e1412f2bb0937d2aa274216c843a709c28c46aabc8f3c453da9aa63', 'candidate': '06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee'}[role]
    assert fixture['eboot_sha256'] == scoped['eboot_sha256'] == base['eboot_sha256'] == expected
    selection = watch(evidence/'selected-INPUTCFG'); validate_record(selection)
    profile = scoped['display_profile']; assert profile in (0, 2)
    assert selection[8:12] == bytes((profile << 2, 21, 1, 64))
    watch(evidence/'selected-PARAM.SFO'); read('effective-config.yml')
    schedule = json.loads(watch(ROOT/'tests/fixtures/wp1407-timed-menu-sequence-stereo.json'))
    commands = []
    for index, planned in enumerate(schedule, 1):
        path = evidence/'commands'/f'{index:04d}.json'
        if not path.exists(): continue
        raw = watch(path); command = json.loads(raw)
        receipt = json.loads(watch(path.with_name(f'{index:04d}.done.json')))
        assert command == dict(sequence=index, **planned)
        assert receipt['command_sha256'] == hashlib.sha256(raw).hexdigest() and receipt['sequence'] == index
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        commands.append(receipt)
    snapshots = []
    for name in ('inventory', 'world-recovery'):
        path = evidence/'commands'/f'{name}.png'
        if not path.exists(): continue
        row = json.loads(watch(path.with_suffix('.json')))
        watch(path, row['png_sha256'])
        assert row['host_identity_sha256'] == hashlib.sha256(watch(evidence/'host-runtime-pid.json')).hexdigest()
        assert not row['guest_log_read'] and not row['guest_memory_read']
        snapshots.append(dict(name=name, png=str(path), sha256=row['png_sha256'], native_framebuffer_proof=False))
    tty = read('TTY.log'); read('RPCS3.log')
    helper = read('vgamepad.out'); helper_error = read('vgamepad.err')
    dimensions = (1280, 1470) if profile == 2 else (1280, 720)
    images = []
    names = [('openmw_ps3_wp1298_nearby_readback.txt', 'openmw_ps3_wp1298_nearby_frame.ppm')]
    names += [(f'openmw_ps3_wp1324_later_{n}.txt', f'openmw_ps3_wp1324_later_{n}.ppm') for n in (1, 2, 3)]
    names += [('openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt', 'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm')]
    for marker_name, ppm_name in names:
        if not (evidence/marker_name).exists() or not (evidence/ppm_name).exists(): continue
        marker, = records(read(marker_name), 'OPENMW_PS3_NATIVE_WORLD_READBACK')
        raw = watch(evidence/ppm_name)
        width, height, pixels = read_p6(evidence/ppm_name)
        assert len(raw) == int(marker['image_bytes']) and marker['image_written'] == '1'
        fnv = 1469598103934665603
        for byte in pixels: fnv = ((fnv ^ byte)*1099511628211) & 0xffffffffffffffff
        assert f'{fnv:016x}' == marker['image_hash']
        png = (evidence/ppm_name).with_suffix('.verified.png'); assert not png.exists()
        Image.frombytes('RGB', (width, height), pixels).save(png)
        with Image.open(png) as image:
            assert image.mode == 'RGB' and image.size == (width, height) and image.tobytes() == pixels
        watch(png)
        eyes = [pixels]; gap = None
        if profile == 2 and (width, height) == dimensions:
            row_bytes = width*3
            eyes = [pixels[:720*row_bytes], pixels[750*row_bytes:]]
            gap = not any(pixels[720*row_bytes:750*row_bytes])
        metrics = []
        for eye in eyes:
            colors = Counter(zip(eye[0::3], eye[1::3], eye[2::3])); total = len(eye)//3
            metrics.append(dict(unique_colors=len(colors), nonblack=total-colors[(0, 0, 0)],
                pixels=total, initial_clear_pixels=colors[(32, 64, 255)]))
        images.append(dict(ppm=ppm_name, png=str(png), png_sha256=checked[str(png.resolve())],
            width=width, height=height, fnv_verified=True, lossless_conversion_verified=True,
            marker=marker, eyes=metrics, frame_packed_gap_black=gap))
    work = records(tty, 'OPENMW_PS3_WP1336_RENDER_WORK')
    engine = {r['frame']: r for r in records(tty, 'OPENMW_PS3_WP1335_ENGINE_PHASE')}
    cache = {r['frame']: r for r in records(tty, 'OPENMW_PS3_WP1357_UI_CACHE')}
    assert len({r['frame'] for r in work}) == len(work)
    menu = [r for r in work if int(r['ui_submit_calls']) > 500]
    groups = {}
    if menu:
        first, last = int(menu[0]['frame']), int(menu[-1]['frame'])
        for name, rows, skip in (
            ('before_inventory', [r for r in work if int(r['frame']) < first], 12),
            ('inventory_open', menu, 3),
            ('after_inventory', [r for r in work if int(r['frame']) > last], 3)):
            accepted = [r for r in rows[skip:] if r['valid'] == '1']
            engines = [engine[r['frame']] for r in accepted if r['frame'] in engine]
            caches = [cache[r['frame']] for r in accepted if r['frame'] in cache]
            groups[name] = dict(samples=len(accepted), discarded_initial_samples=skip,
                frames=[int(r['frame']) for r in accepted],
                ui_call_histogram=dict(Counter(int(r['ui_submit_calls']) for r in accepted)),
                median_render_us={key: statistics.median(int(r[key]) for r in accepted) for key in
                    ('world_callback_us', 'ui_submit_us', 'idle_wait_us', 'frame_present_us') if accepted},
                median_engine_us={key: statistics.median(int(r[key]) for r in engines) for key in
                    ('total_us', 'rendering_us', 'physics_us', 'gui_us', 'input_us') if engines},
                median_ui_cache={key: statistics.median(int(r[key]) for r in caches) for key in
                    ('batches', 'geometry_uploads', 'geometry_hits', 'capacity', 'texture_uploads') if caches})
    errors = [line for line in tty.splitlines() if any(token in line for token in
        ('UI_STAGING_OOM', 'UI_REJECT', 'UI_FAILURE', 'MyGUI fatal error', 'Error in frame', 'Failed to load saved game'))]
    checks = dict(scoped['checks'])
    checks.update(independent_payload_owner_audit=audit['passed'], six_scheduled_commands=len(commands) == 6,
        command_schedule_honored=bool(commands) and all(0 <= r['started_seconds']-r['scheduled_seconds'] < 2 for r in commands),
        helper_clean=not helper_error and 'WP1407_TIMED_PAD_DONE commands=6 finished=1 guest_reads=0' in helper,
        host_snapshots_collected=len(snapshots) == 2,
        five_native_frames=len(images) == 5,
        native_dimensions=bool(images) and all((r['width'], r['height']) == dimensions for r in images),
        native_frames_nonblank=bool(images) and all(e['unique_colors'] > 128 and e['nonblack'] > e['pixels']//10
            for r in images for e in r['eyes']),
        frame_packed_gap=profile != 2 or bool(images) and all(r['frame_packed_gap_black'] for r in images),
        menu_timing_samples=groups.get('inventory_open', {}).get('samples', 0) >= 20,
        world_recovery_timing_samples=groups.get('after_inventory', {}).get('samples', 0) >= 10,
        no_render_errors=not errors, closed_observation=base['host_observation_completed'] and not base['live_guest_log_reads'])
    watch(__file__)
    result = dict(work_package='WP-1409', evidence=str(evidence), role=role, eboot_sha256=expected,
        display_profile=profile, closed_and_audited=True, elapsed_seconds=base['elapsed_seconds'],
        checks=checks, failed_checks=[k for k, v in checks.items() if not v], scoped_checks_passed=all(checks.values()),
        generic_session_gate_passed=base['passed'], commands=commands, images=images, host_snapshots=snapshots,
        render_samples=len(work), engine_samples=len(engine), groups=groups, render_errors=errors,
        ai_toggle_requested=True, ai_state_read_directly=False,
        residency_updates=records(tty,'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE'),
        residency_retirements=records(tty,'OPENMW_PS3_EXTERIOR_RESIDENCY_RETIRE'),
        preview_captures=records(tty, 'OPENMW_PS3_PREVIEW_CAPTURE'),
        overlapping_render_scopes_not_additive=True, visual_inspection_completed=False,
        controlled_performance_comparison=False, hardware_fps_verified=False, physical_ps3_evidence=False,
        hardware_freeze_resolved=False, production_baseline_promoted=False, checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1409_STATIC_REVIEW role='+role+' passed='+str(result['scoped_checks_passed'])+
        ' groups='+str({key: row['samples'] for key, row in groups.items()})+' failed='+','.join(result['failed_checks']))


if __name__ == '__main__':
    main()
