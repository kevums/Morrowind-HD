"""Run a fixed menu sequence from host launch time, without reading guest evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('stop-file', 'profile-input', 'profile-output', 'command-directory',
                 'capture-ready', 'observation-stop', 'host-identity', 'schedule'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--hold-seconds', type=int, required=True)
    args = parser.parse_args()
    assert 240 <= args.hold_seconds <= 2000
    assert args.command_directory.is_dir() and not list(args.command_directory.iterdir())
    assert not args.stop_file.exists() and not args.profile_output.exists()
    assert not args.capture_ready.exists() and not args.observation_stop.exists()
    schedule_bytes = args.schedule.read_bytes()
    schedule = json.loads(schedule_bytes)
    assert schedule == [
        {'at_seconds': 125, 'kind': 'button', 'button': 'b', 'duration_ms': 700},
        {'at_seconds': 128, 'kind': 'button', 'button': 'b', 'duration_ms': 700},
        {'at_seconds': 132, 'kind': 'capture'},
        {'at_seconds': 134, 'kind': 'host_snapshot', 'name': 'inventory'},
        {'at_seconds': 140, 'kind': 'button', 'button': 'b', 'duration_ms': 700},
        {'at_seconds': 155, 'kind': 'host_snapshot', 'name': 'world-recovery'},
        {'at_seconds': 190, 'kind': 'finish'},
    ]
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root/'.cache/wp1170-vgamepad'))
    sys.path.insert(0, str(root/'tools'))
    import vgamepad as vg
    from prepare_rpcs3_virtual_pad_profile import profile_for_user_index, virtual_pad_user_index
    pad = vg.VX360Gamepad()
    pad.reset(); pad.update()
    index = virtual_pad_user_index(pad)
    with args.profile_output.open('xb') as stream:
        stream.write(profile_for_user_index(args.profile_input.read_bytes(), index))
    print(f'WP1407_TIMED_PAD_READY user_index={index}', flush=True)
    beginning = time.monotonic()
    anchor = None
    sequence = 0
    finished = False
    try:
        while time.monotonic()-beginning < args.hold_seconds and not args.stop_file.exists():
            if anchor is None:
                if args.host_identity.exists():
                    try:
                        identity = json.loads(args.host_identity.read_bytes())
                    except (json.JSONDecodeError, PermissionError):
                        time.sleep(.05)
                        continue
                    # This file is written by the host runner, never the guest.
                    assert identity['pid'] > 0 and Path(identity['rpcs3']).name.lower() == 'rpcs3.exe'
                    assert Path(identity['eboot']).name == 'EBOOT.BIN'
                    stamp = datetime.fromisoformat(identity['started_utc'].replace('Z', '+00:00'))
                    elapsed = (datetime.now(timezone.utc)-stamp).total_seconds()
                    assert 0 <= elapsed < 30
                    anchor = time.monotonic()-elapsed
                    (args.command_directory/'host-anchor.json').write_bytes((json.dumps(dict(
                        identity=identity, host_identity_sha256=hashlib.sha256(args.host_identity.read_bytes()).hexdigest(),
                        schedule_sha256=hashlib.sha256(schedule_bytes).hexdigest(),
                        initial_elapsed_seconds=elapsed), indent=2)+'\n').encode())
                time.sleep(.05)
                continue
            elapsed = time.monotonic()-anchor
            if sequence == len(schedule) or elapsed < schedule[sequence]['at_seconds']:
                time.sleep(.05)
                continue
            planned = schedule[sequence]
            sequence += 1
            command = dict(sequence=sequence, **planned)
            raw = (json.dumps(command, indent=2)+'\n').encode()
            command_path = args.command_directory/f'{sequence:04d}.json'
            with command_path.open('xb') as stream:
                stream.write(raw)
            started = time.monotonic()-anchor
            snapshot_code = None
            if planned['kind'] == 'button':
                pad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_B); pad.update()
                deadline = time.monotonic()+planned['duration_ms']/1000
                while time.monotonic() < deadline and not args.stop_file.exists():
                    time.sleep(.02)
                pad.reset(); pad.update()
            elif planned['kind'] == 'capture':
                with args.capture_ready.open('xb') as stream:
                    stream.write(b'WP1407 scheduled native UI readback\n')
            elif planned['kind'] == 'host_snapshot':
                output = args.command_directory/(planned['name']+'.png')
                result = subprocess.run([sys.executable, str(root/'tools/capture_rpcs3_window_wp1370.py'),
                    '--host-identity', str(args.host_identity), '--output', str(output)],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)
                (args.command_directory/(planned['name']+'.capture.out')).write_bytes(result.stdout)
                snapshot_code = result.returncode
            else:
                with args.observation_stop.open('xb') as stream:
                    stream.write(b'WP1407 scheduled observation complete\n')
                finished = True
            receipt = dict(sequence=sequence, command_sha256=hashlib.sha256(raw).hexdigest(),
                kind=planned['kind'], scheduled_seconds=planned['at_seconds'],
                started_seconds=started, ended_seconds=time.monotonic()-anchor,
                axes_neutral_after=True, guest_log_read=False, snapshot_exit_code=snapshot_code)
            command_path.with_name(f'{sequence:04d}.done.json').write_bytes(
                (json.dumps(receipt, indent=2)+'\n').encode())
            print('WP1407_COMMAND_DONE '+json.dumps(receipt), flush=True)
    finally:
        pad.reset(); pad.update()
    print(f'WP1407_TIMED_PAD_DONE commands={sequence} finished={int(finished)} guest_reads=0', flush=True)
    return 0 if sequence == len(schedule) and finished else 1


if __name__ == '__main__':
    sys.exit(main())
