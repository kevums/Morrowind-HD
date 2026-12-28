#!/usr/bin/env python3
"""Inspect CLOSED main-scene-clear candidate evidence; retain failures and separate timing from FPS."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics

from PIL import Image
from assess_map_menu_wp1355 import records
from analyze_ps3_stereo_ppm import read_p6
from write_ps3_pregame_display_record_wp1209 import validate_record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    evidence = args.evidence.resolve(strict=True)
    root = Path(__file__).resolve().parents[1]
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        data = path.read_bytes()
        value = hashlib.sha256(data).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return data

    def read(name): return watch(evidence/name).decode('utf-8-sig')

    audit = json.loads(read('post-run-payload-audit.json'))
    assert audit['selected_rpcs3_stopped'] and audit['passed']
    assert (audit['payload_count'], audit['owner_count']) == (411, 6)
    scoped = json.loads(read('wp1380-main-scene-profiles-v2-result.json'))
    base = json.loads(read('result.json'))
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    frozen = json.loads(watch(args.inputs))
    for path, value in frozen.items(): watch(path, value)
    for copy, original in (
        ('executed-runner.ps1','scripts/run-main-scene-profiles-v2-rpcs3-wp1380.ps1'),
        ('executed-helper.py','scripts/wp1373-vgamepad-ui.py'),
        ('executed-base-runner.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1')):
        assert watch(evidence/copy) == watch(root/original)
    loop = read('executed-base-runner.ps1').split('while (-not $process.HasExited',1)[1].split('$timedOut =',1)[0]
    assert not re.search(r'Get-Content|ReadAll|ReadToEnd|OpenRead',loop)
    native = json.loads(read('native-audit.json'))
    boot = json.loads(read('boot-isolation.json'))
    fixture = json.loads(read('fixture-stage-identity.json'))
    assert native['verification_passed'] and native['native_identity_sha256'] == boot['native_identity_sha256'] == fixture['native_identity_sha256']
    assert scoped['eboot_sha256'] == base['eboot_sha256'] == fixture['eboot_sha256']
    selection = watch(evidence/'selected-INPUTCFG')
    validate_record(selection)
    profile = scoped['display_profile']
    assert profile in (0,1,2,3,4)
    assert selection[8:12] == bytes((profile << 2,21,1,64))
    read('effective-config.yml'); watch(evidence/'selected-PARAM.SFO')
    tty = read('TTY.log'); read('RPCS3.log')
    targets = records(tty, 'OPENMW_PS3_STEREO_TARGETS')
    expected_surface = {0:'1280x720', 1:'1920x1080', 2:'1280x1470', 3:'1280x720', 4:'1920x1080'}[profile]
    expected_logical = '1920x1080' if profile in (1,4) else '1280x720'
    expected_eye = '960x1080' if profile == 4 else '1280x720'
    target_ok = not targets if profile < 2 else bool(targets) and all(
        r['profile'] == str(profile) and r['mode'] == str(profile-1)
        and r['surface'] == expected_surface and r['logical'] == expected_logical
        and r['eye'] == expected_eye and r['targets'] == '2' and r['depth_step'] == '10'
        for r in targets)
    helper = read('vgamepad.out'); read('vgamepad.err')
    commands = []
    for path in sorted((evidence/'commands').glob('*.json')):
        if not re.fullmatch(r'\d{4}',path.stem): continue
        data = watch(path)
        command = json.loads(data)
        receipt = json.loads(watch(path.with_name(path.stem+'.done.json')))
        assert command['sequence'] == receipt['sequence'] == len(commands)+1
        assert receipt['command_sha256'] == hashlib.sha256(data).hexdigest()
        assert receipt['kind'] == command['kind'] and not receipt['guest_log_read']
        assert receipt['axes_neutral_after']
        commands.append(dict(command=command,receipt=receipt))
    assert commands and len(commands) == len(re.findall(r'^WP1373_COMMAND_DONE ',helper,re.M))
    images = []
    for stem in ('openmw_ps3_wp1298_nearby_', 'openmw_ps3_wp1182_post_chargen_visible_ui_',
                 'openmw_ps3_wp1324_later_1', 'openmw_ps3_wp1324_later_2', 'openmw_ps3_wp1324_later_3'):
        if stem.endswith('_'):
            marker_name, ppm_name = stem+'readback.txt', stem+'frame.ppm'
        else:
            marker_name, ppm_name = stem+'.txt', stem+'.ppm'
        if not (evidence/ppm_name).exists(): continue
        markers = records(read(marker_name),'OPENMW_PS3_NATIVE_WORLD_READBACK')
        assert len(markers) == 1 and markers[0]['image_written'] == '1'
        raw = watch(evidence/ppm_name)
        width,height,pixels = read_p6(evidence/ppm_name)
        assert len(raw) == int(markers[0]['image_bytes'])
        fnv = 1469598103934665603
        for byte in pixels: fnv = ((fnv ^ byte)*1099511628211) & 0xffffffffffffffff
        assert f'{fnv:016x}' == markers[0]['image_hash']
        png = (evidence/ppm_name).with_suffix('.verified.png')
        assert not png.exists()
        Image.frombytes('RGB',(width,height),pixels).save(png)
        with Image.open(png) as image:
            assert image.mode == 'RGB' and image.size == (width,height) and image.tobytes() == pixels
        watch(png)
        images.append(dict(ppm=ppm_name,png=str(png),png_sha256=checked[str(png.resolve())],
            width=width,height=height,marker=markers[0],fnv_verified=True,lossless_conversion_verified=True))
    dimensions_ok = bool(images) and all(
        f"{r['width']}x{r['height']}" == expected_surface for r in images)
    work = records(tty,'OPENMW_PS3_WP1336_RENDER_WORK')
    engine = {r['frame']:r for r in records(tty,'OPENMW_PS3_WP1335_ENGINE_PHASE')}
    cache = {r['frame']:r for r in records(tty,'OPENMW_PS3_WP1357_UI_CACHE')}
    menu = [r for r in work if int(r['ui_submit_calls']) > 500]
    groups = {}
    if menu:
        first,last = int(menu[0]['frame']),int(menu[-1]['frame'])
        for name, rows, skip in (
            ('before_inventory',[r for r in work if int(r['frame']) < first],12),
            ('inventory_open',menu,3),
            ('after_inventory',[r for r in work if int(r['frame']) > last],3)):
            rr = [r for r in rows[skip:] if r['valid'] == '1']
            ee = [engine[r['frame']] for r in rr if r['frame'] in engine]
            cc = [cache[r['frame']] for r in rr if r['frame'] in cache]
            groups[name] = dict(samples=len(rr),skipped_transition_samples=skip,
                median_render_us={k:statistics.median(int(r[k]) for r in rr) for k in
                    ('world_callback_us','shader_dispatch_us','resource_emit_us','ui_submit_us','idle_wait_us') if rr},
                median_engine_us={k:statistics.median(int(r[k]) for r in ee) for k in
                    ('total_us','rendering_us','physics_us','gui_us','input_us','lua_sync_us') if ee},
                median_ui_cache={k:statistics.median(int(r[k]) for r in cc) for k in
                    ('batches','geometry_uploads','geometry_hits','capacity','texture_uploads') if cc})
    errors = [line for line in tty.splitlines() if any(k in line for k in
        ('UI_STAGING_OOM','UI_REJECT','UI_FAILURE','MyGUI fatal error','Error in frame','Failed to load saved game'))]
    failures = [k for k,v in scoped['checks'].items() if not v]
    waits = records(read('openmw_ps3_w1372_rsx_wait_trace.txt'),'OPENMW_PS3_RSX_WAIT')
    watch(__file__)
    result = dict(work_package='WP-1380-MAIN-SCENE-PROFILES',evidence=str(evidence),closed_and_audited=True,
        original_runner_passed=scoped['passed'],original_failed_checks=failures,
        scoped_checks=len(scoped['checks']),generic_session_gate_passed=base['passed'],
        eboot_sha256=base['eboot_sha256'],display_profile=scoped['display_profile'],
        elapsed_seconds=base['elapsed_seconds'],commands=commands,images=images,
        stereo_targets=targets,stereo_targets_match_profile=target_ok,
        native_capture_dimensions_match_profile=dimensions_ok,
        sequential_eye_alternation_visually_verified=False,
        preview_captures=records(tty,'OPENMW_PS3_PREVIEW_CAPTURE'),
        local_map_captures=records(tty,'OPENMW_PS3_LOCAL_MAP_CAPTURE'),
        fatal_lines=base['fatal_lines'],cell_enomem_lines=base['cell_enomem_lines'],ui_errors=errors,
        wait_trace=waits,engine_samples=len(engine),render_samples=len(work),groups=groups,
        overlapping_render_scopes_not_additive=True,controlled_performance_comparison=False,
        framebuffer_inspected=False,inventory_open_close_accepted=False,menu_performance_fixed=False,
        hardware_fps_verified=False,physical_ps3_evidence=False,hardware_freeze_resolved=False,
        production_baseline_promoted=False,checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k not in
        ('checked_files_sha256','commands','images','wait_trace','local_map_captures')},indent=2))


if __name__ == '__main__': main()
