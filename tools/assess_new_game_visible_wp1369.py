#!/usr/bin/env python3
"""Verify a CLOSED ordinary New Game framebuffer without assuming full chargen."""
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
    scoped = json.loads(read('wp1369-new-game-visible-result.json'))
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
    assert set(failed_checks) <= {'no_chargen_automation'}
    assert base['fatal_lines'] == base['cell_enomem_lines'] == 0
    tty = read('TTY.log'); read('RPCS3.log')
    helper = read('vgamepad.out'); read('vgamepad.err')
    read('executed-runner.ps1'); read('executed-helper.py')
    actions = re.findall(r'WP1369_VGAMEPAD_PULSE (\S+)', helper)
    expected_actions = ['cross_new_game', 'cross_osk_key', 'start_osk_accept', 'cross_name_confirm']
    movement = scoped['movement_requested']
    if movement: expected_actions.extend(['cross_tutorial_dismiss', 'cross_hatch_probe'])
    assert actions == expected_actions
    assert 'WP1369_CAPTURE_READY' in helper and f'WP1369_VGAMEPAD_DONE actions={len(expected_actions)}' in helper
    if movement:
        begins = re.findall(r'WP1369_ROUTE name=(\S+) phase=begin', helper)
        ends = re.findall(r'WP1369_ROUTE name=(\S+) phase=end', helper)
        assert len(begins) == 11 and begins == ends and 'route_complete=1' in helper
    names = records(tty, 'OPENMW_PS3_WP1054_CHARGEN')
    assert [r.get('bytes') for r in names if r.get('stage') == 'name_committed'] == ['1']
    assert [r.get('creation_stage') for r in names if r.get('stage') == 'name_stage_advanced'] == ['1']
    assert 'OSK_AUTOCOMMIT' not in tty and 'CHARGEN_COMPLETION_ACTION' not in tty
    assert not re.search(r'OPENMW_PS3_(WP1181_CHARGEN_COMPLETION|WP1182_POST_CHARGEN_VISIBLE_UI)_CONFIG schema=1 enabled=1', tty)
    renderer_config = records(tty, 'OPENMW_PS3_WP1182_RENDERER_READBACK_CONFIG')
    assert len(renderer_config) == 1 and renderer_config[0]['enabled'] == '1'
    if failed_checks:
        broad_matches = re.findall(r'OPENMW_PS3_WP118[12]_[^\r\n]*CONFIG schema=1 enabled=1', tty)
        assert broad_matches == ['OPENMW_PS3_WP1182_RENDERER_READBACK_CONFIG schema=1 enabled=1']
    stem = 'openmw_ps3_wp1182_post_chargen_visible_ui_'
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
    result = dict(work_package='WP-1369', evidence=str(evidence), eboot_sha256=base['eboot_sha256'],
        elapsed_seconds=base['elapsed_seconds'], closed_and_audited=True, ordinary_entry_checks_passed=True,
        original_runner_passed=scoped['passed'], original_failed_checks=failed_checks,
        renderer_capture_misclassified_by_original_broad_regex=bool(failed_checks),
        name_entry_verified=True, controller_actions=actions, no_internal_chargen_automation=True,
        movement_input_requested=movement, movement_visually_verified=False,
        ship_exit_observed=bool(re.search(r'Loading cell Seyda Neen', tty)),
        race_mode_observed=bool(re.search(r'stage=race', tty)),
        frame_path=str(evidence / (stem + 'frame.ppm')), frame_marker=marker,
        pixel_fnv_verified=True, nonblack_pixels=nonblack, framebuffer_inspected=False,
        scene_visibility_accepted=False, full_chargen_complete=False, physical_ps3_evidence=False,
        production_baseline_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
