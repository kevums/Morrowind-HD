#!/usr/bin/env python3
"""Review CLOSED ordinary New Game evidence for the immediate OSK-abort fix."""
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
        p = evidence / name
        data = p.read_bytes(); checked[str(p)] = hashlib.sha256(data).hexdigest()
        return data.decode('utf-8-sig')
    payload = json.loads(read('post-run-payload-audit.json'))
    assert payload['selected_rpcs3_stopped'] and payload['passed']
    assert payload['payload_count'] == 398 and payload['owner_count'] == 6
    assert all(row['passed'] for row in payload['payloads'] + payload['owner_files'])
    base = json.loads(read('result.json'))
    scoped = json.loads(read('wp1354-new-game-result.json'))
    native = json.loads(read('native-audit.json'))
    assert native['verification_passed'] and native['work_package'] == 'WP-1356'
    assert base['eboot_sha256'] == scoped['eboot_sha256'] == native['isolated_eboot_sha256']
    tty, log = read('TTY.log'), read('RPCS3.log')
    helper = read('vgamepad.out'); read('vgamepad.err')
    for name in ('executed-runner.ps1', 'executed-helper.py', 'executed-wrapper.ps1'): read(name)
    assert re.findall(r'WP1354_VGAMEPAD_PULSE (\S+)', helper) == ['cross_new_game']
    assert 'WP1354_VGAMEPAD_DONE actions=1' in helper
    assert scoped['checks']['ordinary_new_game_order']
    events = [line for line in log.splitlines() if 'cellOskDialog:' in line]
    opened = [line for line in events if 'cellOskDialogLoadAsync(' in line]
    aborted = [line for line in events if 'cellOskDialogAbort()' in line]
    unloaded = [line for line in tty.splitlines() if 'WP610_OSK_UNLOADED' in line]
    times = []
    for line in opened:
        stamp = re.search(r'(\d+):(\d\d):(\d\d\.\d+) ', line)
        if stamp: times.append(int(stamp[1])*3600 + int(stamp[2])*60 + float(stamp[3]))
    # Base elapsed includes startup/cleanup, so retain the raw time rather than
    # claiming exact OSK dwell. A wide 30-second margin separates the prior
    # millisecond abort from an open keyboard near the observation boundary.
    margin = base['elapsed_seconds'] - times[-1] if times else None
    observed = len(opened) == 1 and 'WP610_OSK_LOADED' in tty and not aborted and not unloaded
    observed = observed and margin is not None and margin >= 30
    report = dict(work_package='WP-1356', evidence=str(evidence), eboot_sha256=base['eboot_sha256'],
        elapsed_seconds=base['elapsed_seconds'], inherited_base_passed=base['passed'],
        ordinary_entry_checks_passed=scoped['passed'], failed_entry_checks=[k for k,v in scoped['checks'].items() if not v],
        osk_api_events=events, osk_tty_events=[line for line in tty.splitlines() if 'OSK_' in line],
        osk_open_api_seconds=times, approximate_observation_margin_seconds=margin,
        automatic_abort_avoided=bool(observed), guest_abort_calls=len(aborted),
        no_fatal_or_enomem=base['fatal_lines'] == base['cell_enomem_lines'] == 0,
        closed_payload_and_owner_audit_passed=True, controller_actions=['cross_new_game'],
        name_entry_verified=False, chargen_complete=False, scene_visibility_accepted=False,
        physical_ps3_evidence=False, production_baseline_promoted=False,
        checked_files_sha256=checked)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('checked_files_sha256','osk_api_events','osk_tty_events')}))


if __name__ == '__main__': main()
