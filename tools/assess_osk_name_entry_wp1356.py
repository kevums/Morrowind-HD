#!/usr/bin/env python3
"""Review CLOSED external-controller name entry without claiming full chargen."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    evidence = args.evidence.resolve(strict=True)
    checked = {}
    def read(name):
        p = evidence / name; data = p.read_bytes()
        checked[str(p)] = hashlib.sha256(data).hexdigest()
        return data.decode('utf-8-sig')
    payload = json.loads(read('post-run-payload-audit.json'))
    assert payload['selected_rpcs3_stopped'] and payload['passed']
    assert payload['payload_count'] == 398 and payload['owner_count'] == 6
    assert all(row['passed'] for row in payload['payloads'] + payload['owner_files'])
    base = json.loads(read('result.json'))
    scoped = json.loads(read('wp1356-name-entry-result.json'))
    native = json.loads(read('native-audit.json'))
    assert native['verification_passed'] and native['work_package'] == 'WP-1356'
    assert base['eboot_sha256'] == scoped['eboot_sha256'] == native['isolated_eboot_sha256']
    tty, log = read('TTY.log'), read('RPCS3.log')
    helper = read('vgamepad.out'); read('vgamepad.err')
    for name in ('executed-runner.ps1', 'executed-helper.py', 'executed-wrapper.ps1'): read(name)
    actions = re.findall(r'WP1356_VGAMEPAD_PULSE (\S+)', helper)
    assert actions == ['cross_new_game','cross_osk_key','start_osk_accept','cross_name_confirm']
    assert 'WP1356_VGAMEPAD_DONE actions=4' in helper
    assert scoped['checks']['ordinary_new_game_order']
    events = [line for line in log.splitlines() if 'cellOskDialog:' in line]
    text_sizes = [int(n) for n in re.findall(r'WP610_OSK_TEXT bytes=(\d+)', tty)]
    names = [int(n) for n in re.findall(r'OPENMW_PS3_WP1054_CHARGEN schema=1 stage=name_committed bytes=(\d+)', tty)]
    stages = [int(n) for n in re.findall(r'OPENMW_PS3_WP1054_CHARGEN schema=1 stage=name_stage_advanced creation_stage=(\d+)', tty)]
    container_released = 'OPENMW_PS3_WP1055_OSK_CONTAINER_RELEASE schema=1 stage=post_use valid=0' in tty
    no_internal_automation = 'OSK_AUTOCOMMIT' not in tty and not re.search(r'OPENMW_PS3_WP118[12]_[^\r\n]*CONFIG schema=1 enabled=1', tty)
    accepted = len(text_sizes) == len(names) == 1 and text_sizes[0] > 0 and names[0] == text_sizes[0]
    accepted = accepted and no_internal_automation and 'WP610_OSK_UNLOADED result=0' in tty
    accepted = accepted and stages == [1] and container_released
    report = dict(work_package='WP-1356', evidence=str(evidence), eboot_sha256=base['eboot_sha256'],
        elapsed_seconds=base['elapsed_seconds'], inherited_base_passed=base['passed'],
        ordinary_entry_checks_passed=scoped['passed'], failed_entry_checks=[k for k,v in scoped['checks'].items() if not v],
        controller_actions=actions, osk_api_events=events,
        osk_tty_events=[line for line in tty.splitlines() if 'OSK_' in line],
        chargen_events=[line for line in tty.splitlines() if 'CHARGEN' in line],
        text_event_bytes=text_sizes, committed_name_bytes=names, no_internal_name_or_chargen_automation=no_internal_automation,
        creation_stages_after_name=stages, osk_container_released=container_released,
        name_entry_verified=bool(accepted), chargen_complete=False, scene_visibility_accepted=False,
        guest_abort_calls=sum('cellOskDialogAbort()' in line for line in events),
        no_fatal_or_enomem=base['fatal_lines'] == base['cell_enomem_lines'] == 0,
        closed_payload_and_owner_audit_passed=True, physical_ps3_evidence=False,
        production_baseline_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('checked_files_sha256','osk_api_events','osk_tty_events','chargen_events')}))


if __name__ == '__main__': main()
