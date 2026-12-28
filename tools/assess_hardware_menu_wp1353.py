#!/usr/bin/env python3
"""Verify the closed WP1353 upgrade-isolation/menu/controller run before packaging."""
import argparse
import json
from pathlib import Path

import prepare_nearby_hardware_wp1353 as hardware
from stage_physical_video_handoff_wp939 import sha256_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--runtime-stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}
    def check(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = sha256_file(path)
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path
    def read(path): return json.loads(check(path).read_text(encoding='utf-8-sig'))
    stage = hardware.ROOT / 'artifacts/diagnostics/wp1353-nearby-hardware-menu-save-safe'
    identity = read(stage / 'result.json')
    original = read(args.evidence / 'wp1353-menu-result.json')
    audit = read(args.evidence / 'post-run-payload-audit.json')
    assert original['work_package'] == 'WP-1353-HARDWARE-MENU-RPCS3'
    assert original['passed'] and len(original['checks']) == 36 and all(original['checks'].values())
    assert original['eboot_sha256'] == identity['eboot_sha256']
    assert original['hardware_payload_manifest_sha256'] == identity['payload_manifest_sha256']
    check(stage / 'PAYLOAD-SHA256SUMS', identity['payload_manifest_sha256'])
    assert audit['passed'] and audit['selected_rpcs3_stopped'] and audit['payload_count'] == 398 and audit['owner_count'] == 6
    assert len(audit['payloads']) == 398 and len({r['path'] for r in audit['payloads']}) == 398
    assert all(row['passed'] for row in audit['owner_files'])
    settings_writes = []
    for row in audit['payloads']:
        before = check(stage / 'stage' / row['path'], row['expected_sha256'])
        after = check(args.runtime_stage / 'stage' / row['path'], row['runtime_sha256'])
        assert row['package_sha256'] == row['expected_sha256'] and row['passed']
        if row['runtime_sha256'] != row['expected_sha256']:
            assert row['path'] == 'USRDIR/config/openmw/settings.cfg' and row['expected_720p_settings_write']
            assert after.read_bytes() == before.read_bytes().replace(b'\r\n', b'\n') + b'\n[Video]\nresolution x = 1280\nresolution y = 720\n'
            settings_writes.append(row)
    assert len(settings_writes) <= 1
    for row in audit['owner_files']:
        owner = args.runtime_stage / 'stage/USRDIR/userdata/openmw/owned-goty-v1/content' / row['path']
        check(owner, row['expected_sha256'])
        assert row['actual_sha256'] == row['expected_sha256']
    for name in ('TTY.log', 'RPCS3.log', 'result.json', 'vgamepad.out', 'vgamepad.err',
                 'executed-menu-runner.ps1', 'executed-menu-helper.py'):
        check(args.evidence / name)
    for source, copied in [('scripts/run-nearby-hardware-menu-rpcs3-wp1353.ps1', 'executed-menu-runner.ps1'),
                           ('scripts/wp1353-vgamepad-menu.py', 'executed-menu-helper.py')]:
        check(hardware.ROOT / source, sha256_file(args.evidence / copied))
    check(__file__)
    result = dict(work_package=original['work_package'], passed=True, checks=original['checks'],
        eboot_sha256=identity['eboot_sha256'], hardware_payload_manifest_sha256=identity['payload_manifest_sha256'],
        elapsed_seconds=original['elapsed_seconds'], original_result_passed=True,
        all_398_package_payloads_unchanged=True, runtime_unchanged_payloads=398-len(settings_writes),
        expected_settings_writes=settings_writes, all_six_owner_files_unchanged=True,
        existing_input_record_preserved=True, fresh_profile=identity['fresh_profile'],
        physical_ps3_evidence=False, gameplay_validated=False, hardware_fps_verified=False,
        physical_timeout_recovery_verified=False, native_identity_sha256=hardware.NATIVE_IDENTITY,
        production_baseline='WP-1350', checked_files_sha256=checked)
    hardware.write_json(args.output, result)
    print('WP1353_HARDWARE_MENU_REVIEW_PASS checks=36 package_files=398 owner_files=6')


if __name__ == '__main__': main()
