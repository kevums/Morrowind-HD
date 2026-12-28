#!/usr/bin/env python3
"""Timed ordinary New Game controller input; no live guest reads."""
import argparse
from pathlib import Path
import sys
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('stop-file','profile-input','profile-output','capture-ready','command-directory','observation-stop'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--hold-seconds', type=int, required=True)
    parser.add_argument('--capture-seconds', type=int, required=True)
    args = parser.parse_args()
    assert 540 <= args.capture_seconds < args.hold_seconds <= 780
    # This preflight is before the runner starts the guest.
    assert not args.capture_ready.exists() and not args.observation_stop.exists()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.cache/wp1170-vgamepad'))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
    import vgamepad as vg
    from prepare_rpcs3_virtual_pad_profile import profile_for_user_index, virtual_pad_user_index
    pad = vg.VX360Gamepad()
    pad.reset(); pad.update()
    index = virtual_pad_user_index(pad)
    with args.profile_output.open('xb') as stream:
        stream.write(profile_for_user_index(args.profile_input.read_bytes(), index))
    start = time.monotonic()
    print(f'WP1375_VGAMEPAD_READY user_index={index}', flush=True)
    actions = [(90, 'cross_new_game', vg.XUSB_BUTTON.XUSB_GAMEPAD_A),
        (420, 'cross_osk_key', vg.XUSB_BUTTON.XUSB_GAMEPAD_A),
        (423, 'start_osk_accept', vg.XUSB_BUTTON.XUSB_GAMEPAD_START),
        (430, 'cross_name_confirm', vg.XUSB_BUTTON.XUSB_GAMEPAD_A),
        (490, 'cross_tutorial_dismiss', vg.XUSB_BUTTON.XUSB_GAMEPAD_A)]
    completed = 0
    captured = False
    try:
        while time.monotonic()-start < args.hold_seconds and not args.stop_file.exists():
            elapsed = time.monotonic()-start
            if completed < len(actions) and elapsed >= actions[completed][0]:
                _, name, button = actions[completed]
                pad.press_button(button=button); pad.update()
                time.sleep(1.0 if name == 'cross_tutorial_dismiss' else .25)
                pad.release_button(button=button); pad.update()
                completed += 1
                print(f'WP1375_VGAMEPAD_PULSE {name} elapsed={time.monotonic()-start:.3f}', flush=True)
            if not captured and elapsed >= args.capture_seconds:
                with args.capture_ready.open('xb') as stream:
                    stream.write(b'WP1375 external framebuffer capture after ordinary New Game input\n')
                captured = True
                print(f'WP1375_NATIVE_CAPTURE_REQUEST elapsed={elapsed:.3f} guest_reads=0', flush=True)
            time.sleep(.05)
    finally:
        pad.reset(); pad.update()
    print(f'WP1375_VGAMEPAD_DONE actions={completed} capture={int(captured)}', flush=True)
    return 0 if completed == len(actions) and captured else 1


if __name__ == '__main__':
    sys.exit(main())
