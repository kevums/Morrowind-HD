#!/usr/bin/env python3
"""Exercise ordinary menu navigation and Options, without reading live guest logs."""
import argparse
from pathlib import Path
import sys
import time
import gc

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--stop-file', type=Path, required=True)
parser.add_argument('--profile-input', type=Path, required=True)
parser.add_argument('--profile-output', type=Path, required=True)
args = parser.parse_args()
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
print(f'WP1312_VGAMEPAD_READY user_index={index}', flush=True)
start = time.monotonic()
actions = [(45, 'down', vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN),
           (47, 'up', vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP),
           (49, 'down', vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN),
           (51, 'cross', vg.XUSB_BUTTON.XUSB_GAMEPAD_A),
           (55, 'circle', vg.XUSB_BUTTON.XUSB_GAMEPAD_B),
           (62, 'disconnect', None), (68, 'reconnect', None),
           (73, 'up_after_reconnect', vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP),
           (75, 'down_after_reconnect', vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN),
           (77, 'cross_after_reconnect', vg.XUSB_BUTTON.XUSB_GAMEPAD_A),
           (81, 'circle_after_reconnect', vg.XUSB_BUTTON.XUSB_GAMEPAD_B)]
# Allow cold expansion loading and initial menu reconstruction to settle.
actions = [(when + 30, name, button) for when, name, button in actions]
completed = 0
while time.monotonic() - start < 240:
    if args.stop_file.exists():
        break
    if completed < len(actions) and time.monotonic() - start >= actions[completed][0]:
        _, name, button = actions[completed]
        if name == 'disconnect':
            pad = None
            gc.collect()
        elif name == 'reconnect':
            pad = vg.VX360Gamepad()
            pad.reset()
            pad.update()
            if virtual_pad_user_index(pad) != index:
                raise RuntimeError('Virtual controller reconnected on a different XInput slot')
        else:
            pad.press_button(button=button)
            pad.update()
            time.sleep(0.25)
            pad.release_button(button=button)
            pad.update()
        print('WP1312_VGAMEPAD_PULSE ' + name, flush=True)
        completed += 1
    time.sleep(0.05)
if pad is not None:
    pad.reset()
    pad.update()
print(f'WP1312_VGAMEPAD_DONE actions={completed}', flush=True)
sys.exit(0 if completed == len(actions) else 1)
