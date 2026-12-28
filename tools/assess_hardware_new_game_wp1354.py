#!/usr/bin/env python3
"""Review CLOSED WP1354 evidence without equating New Game entry with completion."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--closed-readback-source', type=Path)
    args = parser.parse_args()
    assert not args.output.exists(), 'Review output must be new'
    evidence = args.evidence.resolve(strict=True)
    assert evidence.is_relative_to(ROOT / 'reports/runtime')
    checked = {}

    def read(name):
        path = evidence / name
        data = path.read_bytes()
        checked[str(path)] = hashlib.sha256(data).hexdigest()
        return data.decode('utf-8-sig')

    base = json.loads(read('result.json'))
    scoped = json.loads(read('wp1354-new-game-result.json'))
    payload = json.loads(read('post-run-payload-audit.json'))
    assert payload['selected_rpcs3_stopped'], 'Only review closed emulator evidence'
    tty = read('TTY.log')
    rpcs3 = read('RPCS3.log')
    helper = read('vgamepad.out')
    read('vgamepad.err')
    assert scoped['work_package'] == 'WP-1354-HARDWARE-NEW-GAME-RPCS3'
    assert base['eboot_sha256'] == scoped['eboot_sha256'] == (
        '74234e778680c2c3f5d8f0850f185320f033285b7d694a4e54b74fb997b1944b')
    assert scoped['hardware_payload_manifest_sha256'] == (
        '74f276e65d3717110f4c4b45ff36f8c2cd4fc19aa714a57f9d8c3ea2ed11c181')
    assert payload['payload_count'] == len(payload['payloads']) == 398
    assert payload['owner_count'] == len(payload['owner_files']) == 6
    assert payload['passed'] == all(row['passed'] for row in payload['payloads'] + payload['owner_files'])
    assert scoped['passed'] == all(scoped['checks'].values())
    assert not scoped['chargen_complete'] and not scoped['framebuffer_inspected']
    assert re.findall(r'WP1354_VGAMEPAD_PULSE (\S+)', helper) == ['cross_new_game']
    assert 'WP1354_VGAMEPAD_DONE actions=1' in helper
    ordered_entry = bool(re.search(
        r'MENU_ACTION schema=1 phase=click name=newgame.*Starting a new game.*Loading cell Imperial Prison Ship',
        tty, re.S))
    assert ordered_entry == scoped['checks']['ordinary_new_game_order']
    readbacks = [dict(re.findall(r'(\w+)=([^ ]+)', line)) for line in tty.splitlines()
        if line.startswith('OPENMW_PS3_NATIVE_WORLD_READBACK schema=')]
    first_projection = re.search(r'^projection=(.+)$', tty, re.M)
    orthographic_first_draw = bool(first_projection and
        first_projection[1].strip().split(',')[-1] == '0x3f800000')
    first_person = [line for line in tty.splitlines()
        if line.startswith('OPENMW_PS3_FIRST_PERSON_EXTRACTION ')]
    retained_image = None
    if args.closed_readback_source:
        # The stopped-run audit above is required, but the file may still be stale.
        # Match the pixel hash and byte count from this run before retaining it.
        assert len(readbacks) == 1
        source = args.closed_readback_source.resolve(strict=True)
        data = source.read_bytes()
        marker = readbacks[0]
        width, height = int(marker['width']), int(marker['height'])
        header = f'P6\n{width} {height}\n255\n'.encode()
        assert data.startswith(header)
        assert len(data) == int(marker['image_bytes']) == len(header) + width * height * 3
        pixels = data[len(header):]
        fnv = 1469598103934665603
        for value in pixels:
            fnv = ((fnv ^ value) * 1099511628211) & 0xffffffffffffffff
        assert f'{fnv:016x}' == marker['image_hash'], 'Readback is from a different frame/run'
        destination = evidence / 'verified-first-native-frame.ppm'
        assert not destination.exists()
        shutil.copyfile(source, destination)
        checked[str(destination)] = hashlib.sha256(data).hexdigest()
        retained_image = dict(path=str(destination), source=str(source),
            source_mtime_ns=source.stat().st_mtime_ns, pixel_fnv=f'{fnv:016x}',
            sha256=checked[str(destination)], matches_closed_marker=True)
    report = dict(work_package='WP-1354', evidence=str(evidence),
        exact_hardware_eboot_sha256=scoped['eboot_sha256'],
        elapsed_seconds=base['elapsed_seconds'], scoped_passed=scoped['passed'],
        failed_checks=[key for key, value in scoped['checks'].items() if not value],
        scoped_checks=scoped['checks'], original_base_passed=base['passed'],
        base_runner_exit_code=scoped['base_runner_exit_code'],
        controller_actions=['cross_new_game'], ordinary_new_game_entry=ordered_entry,
        loaded_cells=re.findall(r'^.*Loading cell (.+?)\r?$', tty, re.M),
        new_game_failures=[line for line in tty.splitlines() if 'Failed to start new game' in line],
        osk_events=[line for line in tty.splitlines() if 'OSK_' in line],
        osk_api_events=[line for line in rpcs3.splitlines() if 'cellOskDialog:' in line],
        guest_osk_abort_observed='cellOskDialog: cellOskDialogAbort()' in rpcs3,
        fatal_lines=base['fatal_lines'], cell_enomem_lines=base['cell_enomem_lines'],
        readback_rejections=[line for line in tty.splitlines()
            if 'native_readback_path_required' in line],
        owner_and_payload_audit_passed=payload['passed'],
        first_native_draw_orthographic=orthographic_first_draw,
        native_readbacks=readbacks, first_person_extraction_samples=first_person,
        retained_first_frame=retained_image,
        perspective_scene_visibility_validated=False,
        native_world_marker_is_not_scene_acceptance=True,
        framebuffer_inspected=False, name_entry_verified=False, chargen_complete=False,
        physical_ps3_evidence=False, game_code_changed=False,
        production_baseline_promoted=False, hardware_package_promoted=False,
        checked_files_sha256=checked)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in report.items()
        if key not in ('checked_files_sha256', 'scoped_checks', 'osk_events', 'readback_rejections')}))


if __name__ == '__main__':
    main()
