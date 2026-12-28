#!/usr/bin/env python3
"""Keep a test pad alive; apply bounded host-authored commands without guest reads."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time


def read_host_command(path, attempts=40):
    # Windows scanners may briefly hold a newly renamed queue file. Only retry
    # access/sharing denial; malformed commands and other I/O failures remain fatal.
    for attempt in range(attempts):
        try:
            return path.read_bytes()
        except PermissionError:
            if attempt + 1 == attempts:
                raise
            time.sleep(.05)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stop-file', type=Path, required=True)
    parser.add_argument('--profile-input', type=Path, required=True)
    parser.add_argument('--profile-output', type=Path, required=True)
    parser.add_argument('--capture-ready', type=Path, required=True)
    parser.add_argument('--command-directory', type=Path, required=True)
    parser.add_argument('--observation-stop', type=Path, required=True)
    parser.add_argument('--hold-seconds', type=int, default=3600)
    args = parser.parse_args()
    assert 120 <= args.hold_seconds <= 7320
    assert not args.capture_ready.exists() and not args.observation_stop.exists()
    assert args.command_directory.is_dir()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.cache/wp1170-vgamepad'))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
    import vgamepad as vg
    from prepare_rpcs3_virtual_pad_profile import profile_for_user_index, virtual_pad_user_index
    buttons = {name: getattr(vg.XUSB_BUTTON, 'XUSB_GAMEPAD_'+suffix) for name, suffix in {
        'a':'A', 'b':'B', 'x':'X', 'y':'Y', 'start':'START', 'back':'BACK',
        'up':'DPAD_UP', 'down':'DPAD_DOWN', 'left':'DPAD_LEFT', 'right':'DPAD_RIGHT',
        'lb':'LEFT_SHOULDER', 'rb':'RIGHT_SHOULDER', 'ls':'LEFT_THUMB', 'rs':'RIGHT_THUMB'}.items()}
    pad = vg.VX360Gamepad()
    pad.reset(); pad.update()
    start = time.monotonic()
    index = virtual_pad_user_index(pad)
    with args.profile_output.open('xb') as stream:
        stream.write(profile_for_user_index(args.profile_input.read_bytes(), index))
    print(f'WP1422_VGAMEPAD_READY user_index={index}', flush=True)
    # Every input decision comes from the host command directory.
    bootstrap = []
    completed = 0
    sequence = 0
    captured = False
    finished = False

    def wait_milliseconds(duration):
        deadline = time.monotonic()+duration/1000
        while time.monotonic() < deadline and not args.stop_file.exists():
            time.sleep(min(.02, max(0, deadline-time.monotonic())))

    try:
        while time.monotonic()-start < args.hold_seconds and not args.stop_file.exists():
            elapsed = time.monotonic()-start
            if completed < len(bootstrap) and elapsed >= bootstrap[completed][0]:
                _, name, key, duration = bootstrap[completed]
                pad.press_button(button=buttons[key]); pad.update()
                wait_milliseconds(duration)
                pad.reset(); pad.update()
                completed += 1
                print(f'WP1422_BOOTSTRAP name={name} elapsed={time.monotonic()-start:.3f}', flush=True)
            command_path = args.command_directory/f'{sequence+1:04d}.json'
            if completed == len(bootstrap) and command_path.is_file():
                raw = read_host_command(command_path)
                command = json.loads(raw)
                assert command['sequence'] == sequence+1 and not finished
                kind = command['kind']
                assert kind in {'button', 'axes', 'trigger', 'capture', 'finish'}
                assert set(command) <= {'sequence','kind','button','axes','trigger','duration_ms','note'}
                duration = command.get('duration_ms', 0)
                if kind in {'button','axes','trigger'}:
                    assert isinstance(duration, int) and 50 <= duration <= 3000
                    if kind == 'button':
                        pad.press_button(button=buttons[command['button']])
                    elif kind == 'trigger':
                        assert command['trigger'] in {'left','right'}
                        getattr(pad, command['trigger']+'_trigger')(value=255)
                    else:
                        axes = command['axes']
                        assert len(axes)==4 and all(isinstance(x,int) and -32768 <= x <= 32767 for x in axes)
                        pad.left_joystick(x_value=axes[0], y_value=axes[1])
                        pad.right_joystick(x_value=axes[2], y_value=axes[3])
                    pad.update()
                    wait_milliseconds(duration)
                    pad.reset(); pad.update()
                elif kind == 'capture':
                    assert not captured
                    with args.capture_ready.open('xb') as stream:
                        stream.write(b'WP1422 external native capture request\n')
                    captured = True
                else:
                    assert captured
                    # Host-owned stop request. The runner shuts down RPCS3 and
                    # only then reads/copies guest logs and renderer evidence.
                    with args.observation_stop.open('xb') as stream:
                        stream.write(b'WP1422 interactive observation complete\n')
                    finished = True
                sequence += 1
                receipt = dict(sequence=sequence, command_sha256=hashlib.sha256(raw).hexdigest(),
                    kind=kind, elapsed_seconds=time.monotonic()-start, duration_ms=duration,
                    axes_neutral_after=True, guest_log_read=False)
                (args.command_directory/f'{sequence:04d}.done.json').write_bytes(
                    (json.dumps(receipt,indent=2)+'\n').encode())
                print('WP1422_COMMAND_DONE '+json.dumps(receipt), flush=True)
            time.sleep(.05)
    finally:
        pad.reset(); pad.update()
    print(f'WP1422_VGAMEPAD_DONE bootstrap={completed} commands={sequence} captured={int(captured)} finished={int(finished)}', flush=True)
    return 0 if completed == len(bootstrap) and captured else 1


if __name__ == '__main__':
    sys.exit(main())
