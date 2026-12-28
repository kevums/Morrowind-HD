#!/usr/bin/env python3
"""Drive a bounded ordinary New Game ship-route probe with external controller input."""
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
print(f'WP1369_VGAMEPAD_READY user_index={index}', flush=True)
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
    actions.extend([(490, 'cross_tutorial_dismiss', vg.XUSB_BUTTON.XUSB_GAMEPAD_A),
        (540, 'cross_hatch_probe', vg.XUSB_BUTTON.XUSB_GAMEPAD_A)])
# The initial yaw -0.349066 is from CLOSED WP1055 ordinary ship state.
# Compensate left-stick directions for that yaw without moving the camera.
# These timed segments approximate the ship pathgrid; only CLOSED evidence
# can establish progress. There is no guest-state read or position write.
segments = [
    (505.0, 510.0, 'lower_corridor_north', 10191, 28000, 0, 0),
    (510.2, 511.9, 'stair_lane_northwest', 5064, 28000, 0, 0),
    (512.1, 515.6, 'stairs_north', 10191, 28000, 0, 0),
    (516.0, 517.0, 'landing_west', -28000, 10191, 0, 0),
    (517.3, 519.3, 'upper_landing_south', -10191, -28000, 0, 0),
    (519.6, 520.4, 'upper_corridor_east', 28000, -10191, 0, 0),
    (520.7, 523.7, 'upper_corridor_southeast', -4290, -28000, 0, 0),
    (524.0, 526.2, 'upper_corridor_southeast_end', -3100, -28000, 0, 0),
    (526.5, 528.0, 'hatch_approach_south', -10191, -28000, 0, 0),
    (528.3, 528.8, 'hatch_approach_west', -28000, 10191, 0, 0),
    (531.0, 532.0, 'hatch_aim_left', 0, 0, -12000, 0),
] if args.dismiss_tutorial_and_move else []
completed = 0
segment_index = 0
segment_active = False
captured = False
while time.monotonic() - start < 740:
    if args.stop_file.exists(): break
    if completed < len(actions) and time.monotonic() - start >= actions[completed][0]:
        _, name, button = actions[completed]
        pad.press_button(button=button); pad.update()
        time.sleep(1.0 if name in {'cross_tutorial_dismiss', 'cross_hatch_probe'} else 0.25)
        pad.release_button(button=button); pad.update()
        print(f'WP1369_VGAMEPAD_PULSE {name} elapsed={time.monotonic()-start:.3f}', flush=True)
        completed += 1
    if segment_index < len(segments):
        begin, end, name, lx, ly, rx, ry = segments[segment_index]
        elapsed = time.monotonic() - start
        if not segment_active and elapsed >= begin:
            pad.left_joystick(x_value=lx, y_value=ly)
            pad.right_joystick(x_value=rx, y_value=ry)
            pad.update()
            segment_active = True
            print(f'WP1369_ROUTE name={name} phase=begin lx={lx} ly={ly} rx={rx} ry={ry} elapsed={elapsed:.3f}', flush=True)
        if segment_active and elapsed >= end:
            pad.left_joystick(x_value=0, y_value=0)
            pad.right_joystick(x_value=0, y_value=0)
            pad.update()
            segment_active = False
            segment_index += 1
            print(f'WP1369_ROUTE name={name} phase=end elapsed={elapsed:.3f}', flush=True)
    if not captured and time.monotonic() - start >= 575:
        with args.capture_ready.open('xb') as stream:
            stream.write(b'WP1369 external capture request after timed ship-route probe\n')
        captured = True
        print(f'WP1369_CAPTURE_READY elapsed={time.monotonic()-start:.3f}', flush=True)
    time.sleep(0.05)
pad.reset(); pad.update()
print(f'WP1369_VGAMEPAD_DONE actions={completed} route_complete={int(segment_index == len(segments))}', flush=True)
sys.exit(0 if completed == len(actions) and captured and (segment_index == len(segments)) else 1)
