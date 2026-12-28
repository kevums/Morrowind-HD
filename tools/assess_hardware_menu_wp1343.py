#!/usr/bin/env python3
"""Review the closed menu run and its exact, expected 720p settings write."""
import argparse
import json
from pathlib import Path

import prepare_nearby_hardware_wp1343 as hardware
from stage_physical_video_handoff_wp939 import sha256_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--runtime-stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be new')
    root = hardware.ROOT
    stage = root / 'artifacts/diagnostics/wp1343-nearby-hardware-menu-save-safe'
    identity = json.loads((stage / 'result.json').read_bytes())
    original = json.loads((args.evidence / 'wp1343-menu-result.json').read_text(encoding='utf-8-sig'))
    audit = json.loads((args.evidence / 'post-run-payload-audit.json').read_text(encoding='utf-8-sig'))
    assert original['work_package'] == 'WP-1343-HARDWARE-MENU-RPCS3'
    assert original['eboot_sha256'] == identity['eboot_sha256']
    assert original['hardware_payload_manifest_sha256'] == identity['payload_manifest_sha256']
    assert sha256_file(stage / 'PAYLOAD-SHA256SUMS') == identity['payload_manifest_sha256']
    failed = [key for key, value in original['checks'].items() if not value]
    assert failed == ['hardware_and_runtime_payloads_preserved']
    assert len(original['checks']) == 36
    assert audit['selected_rpcs3_stopped'] and audit['payload_count'] == 398 and audit['owner_count'] == 6
    assert all(row['passed'] for row in audit['owner_files'])
    changed = [row for row in audit['payloads'] if not row['passed']]
    assert len(changed) == 1 and changed[0]['path'] == 'USRDIR/config/openmw/settings.cfg'
    payloads = []
    for row in audit['payloads']:
        before = stage / 'stage' / row['path']
        after = args.runtime_stage / 'stage' / row['path']
        assert sha256_file(before) == row['expected_sha256'] == row['package_sha256']
        assert sha256_file(after) == row['runtime_sha256']
        if row['path'] == changed[0]['path']:
            suffix = b'\n[Video]\nresolution x = 1280\nresolution y = 720\n'
            assert after.read_bytes() == before.read_bytes().replace(b'\r\n', b'\n') + suffix
        else:
            assert row['runtime_sha256'] == row['expected_sha256']
        payloads.append(row)
    for row in audit['owner_files']:
        owner = args.runtime_stage / 'stage/USRDIR/userdata/openmw/owned-goty-v1/content' / row['path']
        assert sha256_file(owner) == row['expected_sha256'] == row['actual_sha256']
    checks = dict(original['checks'])
    del checks['hardware_and_runtime_payloads_preserved']
    checks['hardware_payloads_and_expected_runtime_settings'] = True
    evidence_names = ['wp1343-menu-result.json', 'post-run-payload-audit.json', 'TTY.log', 'RPCS3.log',
        'result.json', 'vgamepad.out', 'vgamepad.err', 'executed-menu-runner.ps1']
    result = dict(work_package=original['work_package'], passed=all(checks.values()), checks=checks,
        eboot_sha256=identity['eboot_sha256'], hardware_payload_manifest_sha256=identity['payload_manifest_sha256'],
        elapsed_seconds=original['elapsed_seconds'], original_result_passed=original['passed'],
        original_failed_checks=failed, review='Options normalizes CRLF to LF and appends the current 1280x720 resolution; all existing settings are unchanged.',
        all_398_package_payloads_unchanged=True, runtime_unchanged_payloads=397,
        expected_settings_write=changed[0], all_six_owner_files_unchanged=True,
        existing_input_record_preserved=True, physical_ps3_evidence=False, gameplay_validated=False,
        hardware_fps_verified=False, physical_timeout_recovery_verified=False,
        evidence_sha256={name: sha256_file(args.evidence / name) for name in evidence_names},
        native_identity_sha256=hardware.NATIVE_IDENTITY)
    hardware.write_json(args.output, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('checks', 'evidence_sha256')}))


if __name__ == '__main__':
    main()
