#!/usr/bin/env python3
"""Audit CLOSED New Game evidence without inferring hardware or chargen success."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from assess_map_menu_wp1355 import records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--expected-name', required=True)
    parser.add_argument('--navigation-only', action='store_true',
                        help='Preserve missing native capture as a failed runtime check')
    args = parser.parse_args()
    assert not args.output.exists()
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
    scoped = json.loads(read('wp1370-new-game-visible-result.json'))
    base = json.loads(read('result.json'))
    native = json.loads(read('native-audit.json'))
    assert native['verification_passed'] and native['work_package'] == 'WP-1368'
    hardware = json.loads(read('hardware-stage-identity.json'))
    boot = json.loads(read('boot-isolation.json'))
    assert hardware['native_identity_sha256'] == native['native_identity_sha256'] == boot['native_identity_sha256']
    assert hardware['linked_sha256'] == boot['linked_sha256']
    assert hardware['fresh_profile'] == boot['fresh_profile'] == 'OPENMWPS3-W1369'
    assert hardware['eboot_sha256'] == scoped['eboot_sha256'] == base['eboot_sha256']
    failed_checks = [key for key, value in scoped['checks'].items() if not value]
    allowed_failures = {'ordinary_name_committed'}
    if args.navigation_only:
        allowed_failures |= {'capture_ready_emitted', 'capture_collected'}
    assert set(failed_checks) <= allowed_failures, failed_checks
    assert base['fatal_lines'] == base['cell_enomem_lines'] == 0
    tty = read('TTY.log'); read('RPCS3.log')
    helper = read('vgamepad.out'); read('vgamepad.err')
    read('executed-runner.ps1'); read('executed-helper.py')
    actions = re.findall(r'WP1370_BOOTSTRAP name=(\S+)', helper)
    expected_actions = ['cross_new_game','cross_osk_key','start_osk_accept','cross_name_confirm','cross_tutorial_dismiss']
    assert actions == expected_actions and 'WP1370_VGAMEPAD_DONE bootstrap=5' in helper
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    read('host-runtime-pid.json')
    runner_source = read('executed-base-runner.ps1')
    live_loop = runner_source.split('while (-not $process.HasExited',1)[1].split('$timedOut =',1)[0]
    assert not re.search(r'Get-Content|ReadAll|ReadToEnd|OpenRead', live_loop)
    command_paths = sorted((evidence/'commands').glob('[0-9][0-9][0-9][0-9].json'))
    commands = []
    for sequence, path in enumerate(command_paths,1):
        raw = read('commands/'+path.name, binary=True)
        command = json.loads(raw)
        receipt = json.loads(read('commands/'+path.stem+'.done.json'))
        assert command['sequence'] == receipt['sequence'] == sequence
        assert receipt['command_sha256'] == hashlib.sha256(raw).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        assert receipt['kind'] == command['kind']
        commands.append(command)
    assert commands
    capture_requested = any(c['kind']=='capture' for c in commands)
    assert capture_requested or args.navigation_only
    movement = any(c['kind']=='axes' and (c['axes'][0] or c['axes'][1]) for c in commands)
    names = records(tty, 'OPENMW_PS3_WP1054_CHARGEN')
    name_bytes = [r.get('bytes') for r in names if r.get('stage') == 'name_committed']
    assert name_bytes == [str(len(args.expected_name.encode('utf-8')))]
    assert [r.get('creation_stage') for r in names if r.get('stage') == 'name_stage_advanced'] == ['1']
    assert 'OSK_AUTOCOMMIT' not in tty and 'CHARGEN_COMPLETION_ACTION' not in tty
    assert not re.search(r'OPENMW_PS3_(WP1181_CHARGEN_COMPLETION|WP1182_POST_CHARGEN_VISIBLE_UI)_CONFIG schema=1 enabled=1', tty)
    renderer_config = records(tty, 'OPENMW_PS3_WP1182_RENDERER_READBACK_CONFIG')
    assert len(renderer_config) == 1 and renderer_config[0]['enabled'] == '1'
    stem = 'openmw_ps3_wp1182_post_chargen_visible_ui_'
    if not capture_requested:
        assert not (evidence / (stem + 'frame.ppm')).exists()
        result = dict(work_package='WP-1370', evidence=str(evidence),
            eboot_sha256=base['eboot_sha256'], elapsed_seconds=base['elapsed_seconds'],
            evidence_integrity_verified=True, closed_and_audited=True,
            original_runner_passed=scoped['passed'], original_failed_checks=failed_checks,
            expected_name=args.expected_name, name_byte_count_verified=int(name_bytes[0]),
            original_name_check_assumes_one_byte=True, controller_actions=actions,
            interactive_commands=commands, no_live_guest_log_reads=True,
            no_internal_chargen_automation=True, movement_input_requested=movement,
            native_capture_requested=False, native_framebuffer_accepted=False,
            ship_exit_verified=False, race_mode_observed=any(r.get('stage') == 'race_dialog_visible' for r in names),
            full_chargen_complete=False, physical_ps3_evidence=False,
            production_baseline_promoted=False, checked_files_sha256=checked)
        args.output.write_bytes((json.dumps(result, indent=2) + '\n').encode())
        print(json.dumps({k:v for k,v in result.items()
                         if k not in {'checked_files_sha256','interactive_commands'}}, indent=2))
        return
    read(stem + 'readback_ready.txt')
    markers = records(read(stem + 'readback.txt'), 'OPENMW_PS3_NATIVE_WORLD_READBACK')
    assert len(markers) == 1
    marker = markers[0]
    assert marker['image_written'] == '1'
    ppm = read(stem + 'frame.ppm', binary=True)
    header = b'P6\n1280 720\n255\n'
    assert ppm.startswith(header) and len(ppm) == int(marker['image_bytes']) == 2764816
    pixels = ppm[len(header):]
    fnv = 1469598103934665603
    for byte in pixels:
        fnv = ((fnv ^ byte) * 1099511628211) & 0xffffffffffffffff
    assert f'{fnv:016x}' == marker['image_hash']
    nonblack = sum(any(pixels[i:i+3]) for i in range(0, len(pixels), 3))
    result = dict(work_package='WP-1370', evidence=str(evidence), eboot_sha256=base['eboot_sha256'],
        elapsed_seconds=base['elapsed_seconds'], closed_and_audited=True, ordinary_entry_checks_passed=True,
        original_runner_passed=scoped['passed'], original_failed_checks=failed_checks,
        expected_name=args.expected_name, name_byte_count_verified=int(name_bytes[0]),
        original_name_check_assumes_one_byte=True,
        name_entry_verified=True, controller_actions=actions, interactive_commands=commands, no_live_guest_log_reads=True,
        no_internal_chargen_automation=True,
        movement_input_requested=movement, movement_visually_verified=False,
        ship_exit_observed=bool(re.search(r'Loading cell Seyda Neen', tty)),
        race_mode_observed=bool(re.search(r'WP1054_CHARGEN schema=1 stage=race_dialog_visible', tty)),
        frame_path=str(evidence / (stem + 'frame.ppm')), frame_marker=marker,
        pixel_fnv_verified=True, nonblack_pixels=nonblack, framebuffer_inspected=False,
        scene_visibility_accepted=False, full_chargen_complete=False, physical_ps3_evidence=False,
        production_baseline_promoted=False, checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
