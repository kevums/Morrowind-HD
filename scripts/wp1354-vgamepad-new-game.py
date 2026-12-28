#!/usr/bin/env python3
"""Press Cross once on the settled hardware title menu; do not automate chargen."""
import argparse
from pathlib import Path
import sys
import time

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
print(f'WP1354_VGAMEPAD_READY user_index={index}', flush=True)
start = time.monotonic()
actions = [(90, 'cross_new_game', vg.XUSB_BUTTON.XUSB_GAMEPAD_A)]
completed = 0
while time.monotonic() - start < 600:
    if args.stop_file.exists():
        break
    if completed < len(actions) and time.monotonic() - start >= actions[completed][0]:
        _, name, button = actions[completed]
        pad.press_button(button=button)
        pad.update()
        time.sleep(0.25)
        pad.release_button(button=button)
        pad.update()
        print('WP1354_VGAMEPAD_PULSE ' + name, flush=True)
        completed += 1
    time.sleep(0.05)
if pad is not None:
    pad.reset()
    pad.update()
print(f'WP1354_VGAMEPAD_DONE actions={completed}', flush=True)
sys.exit(0 if completed == len(actions) else 1)
