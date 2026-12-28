#!/usr/bin/env python3
"""Exercise ordinary menu navigation and Options, without reading live guest logs."""
import argparse
from pathlib import Path
import sys
import time
import gc

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--stop-file', type=Path, required=True)
args = parser.parse_args()
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.cache/wp1170-vgamepad'))
import vgamepad as vg

pad = vg.VX360Gamepad()
pad.reset()
pad.update()
print('WP1306_VGAMEPAD_READY', flush=True)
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
        else:
            pad.press_button(button=button)
            pad.update()
            time.sleep(0.25)
            pad.release_button(button=button)
            pad.update()
        print('WP1306_VGAMEPAD_PULSE ' + name, flush=True)
        completed += 1
    time.sleep(0.05)
if pad is not None:
    pad.reset()
    pad.update()
print(f'WP1306_VGAMEPAD_DONE actions={completed}', flush=True)
sys.exit(0 if completed == len(actions) else 1)
