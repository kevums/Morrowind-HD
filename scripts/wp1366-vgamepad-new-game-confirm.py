#!/usr/bin/env python3
"""Repeat ordinary tutorial confirmation later with a one-second external press."""
import argparse
from pathlib import Path
import sys
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--stop-file', type=Path, required=True)
parser.add_argument('--profile-input', type=Path, required=True)
parser.add_argument('--profile-output', type=Path, required=True)
parser.add_argument('--capture-ready', type=Path, required=True)
parser.add_argument('--dismiss-tutorial-and-move', action='store_true')
args = parser.parse_args()
assert not args.capture_ready.exists()
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.cache/wp1170-vgamepad'))
import vgamepad as vg
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from prepare_rpcs3_virtual_pad_profile import profile_for_user_index, virtual_pad_user_index

pad = vg.VX360Gamepad()
pad.reset()
pad.update()
index = virtual_pad_user_index(pad)
with args.profile_output.open('xb') as profile:
    profile.write(profile_for_user_index(args.profile_input.read_bytes(), index))
print(f'WP1366_VGAMEPAD_READY user_index={index}', flush=True)
start = time.monotonic()
# CLOSED control/candidate runs reach the name keyboard at about 363 seconds.
# No guest logs or framebuffer contents are read by this helper.
# The earlier CLOSED 437-second quarter-second press did not dismiss the tutorial.
# Keep name entry unchanged; allow additional settling time and a one-second press.
actions = [(90, 'cross_new_game', vg.XUSB_BUTTON.XUSB_GAMEPAD_A),
    (420, 'cross_osk_key', vg.XUSB_BUTTON.XUSB_GAMEPAD_A),
    (423, 'start_osk_accept', vg.XUSB_BUTTON.XUSB_GAMEPAD_START),
    (430, 'cross_name_confirm', vg.XUSB_BUTTON.XUSB_GAMEPAD_A)]
if args.dismiss_tutorial_and_move:
    actions.append((490, 'cross_tutorial_dismiss', vg.XUSB_BUTTON.XUSB_GAMEPAD_A))
completed = 0
captured = False
walking = False
walk_done = False
while time.monotonic() - start < 650:
    if args.stop_file.exists(): break
    if completed < len(actions) and time.monotonic() - start >= actions[completed][0]:
        _, name, button = actions[completed]
        pad.press_button(button=button); pad.update()
        time.sleep(1.0 if name == 'cross_tutorial_dismiss' else 0.25)
        pad.release_button(button=button); pad.update()
        print(f'WP1366_VGAMEPAD_PULSE {name} elapsed={time.monotonic()-start:.3f}', flush=True)
        completed += 1
    if args.dismiss_tutorial_and_move and not walking and not walk_done and time.monotonic() - start >= 505:
        pad.left_joystick(x_value=0, y_value=32767); pad.update()
        walking = True
        print(f'WP1366_VGAMEPAD_WALK forward=1 elapsed={time.monotonic()-start:.3f}', flush=True)
    if walking and time.monotonic() - start >= 515:
        pad.left_joystick(x_value=0, y_value=0); pad.update()
        walking = False
        walk_done = True
        print(f'WP1366_VGAMEPAD_WALK neutral=1 elapsed={time.monotonic()-start:.3f}', flush=True)
    if not captured and time.monotonic() - start >= 535:
        with args.capture_ready.open('xb') as stream:
            stream.write(b'WP1366 external capture request after ordinary name entry\n')
        captured = True
        print(f'WP1366_CAPTURE_READY elapsed={time.monotonic()-start:.3f}', flush=True)
    time.sleep(0.05)
pad.reset(); pad.update()
print(f'WP1366_VGAMEPAD_DONE actions={completed} walk_complete={int(walk_done)}', flush=True)
sys.exit(0 if completed == len(actions) and captured and (not args.dismiss_tutorial_and_move or walk_done) else 1)
