#!/usr/bin/env python3
"""Open/close inventory between native captures, using file existence only."""
import argparse
from pathlib import Path
import sys
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--module-root', type=Path, required=True)
parser.add_argument('--profile-input', type=Path, required=True)
parser.add_argument('--profile-output', type=Path, required=True)
parser.add_argument('--hold-seconds', type=int, default=600)
parser.add_argument('--draw-after-marker', type=Path)
parser.add_argument('--menu-markers-directory', type=Path, required=True)
parser.add_argument('--select-map-tab', action='store_true')
parser.add_argument('--walk-before-menu-seconds', type=float, default=0)
args = parser.parse_args()
assert 60 <= args.hold_seconds <= 1200
assert 0 <= args.walk_before_menu_seconds <= 3
sys.path.insert(0, str(args.module_root.resolve()))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import vgamepad as vg
from prepare_rpcs3_virtual_pad_profile import profile_for_user_index, virtual_pad_user_index

pad = vg.VX360Gamepad()
pad.reset()
pad.update()
index = virtual_pad_user_index(pad)
with args.profile_output.open('xb') as stream:
    stream.write(profile_for_user_index(args.profile_input.read_bytes(), index))
print(f'WP1310_IDLE_PAD_READY user_index={index} rpc_pad={index + 1} neutral=1', flush=True)
deadline = time.monotonic() + args.hold_seconds
draw_done = False
menus = 0

def pulse(button, name):
    pad.press_button(button=button)
    pad.update()
    print(f'WP1355_PAD_ACTION name={name} pressed=1 monotonic={time.monotonic():.6f}', flush=True)
    time.sleep(1)
    pad.release_button(button=button)
    pad.update()
    print(f'WP1355_PAD_ACTION name={name} released=1 monotonic={time.monotonic():.6f}', flush=True)

while time.monotonic() < deadline:
    if args.draw_after_marker and not draw_done and args.draw_after_marker.is_file():
        pulse(vg.XUSB_BUTTON.XUSB_GAMEPAD_X, 'draw_weapon')
        draw_done = True
    if menus < 2:
        marker = args.menu_markers_directory / f'openmw_ps3_wp1324_later_{menus + 1}.txt'
        # The runner removes all three before launch. Do not read live guest
        # files; final CLOSED captures establish whether the action succeeded.
        if marker.is_file():
            if menus == 0 and args.walk_before_menu_seconds:
                pad.left_joystick(x_value=32767, y_value=0)
                pad.update()
                print(f'WP1355_PAD_ACTION name=walk_right pressed=1 seconds={args.walk_before_menu_seconds}', flush=True)
                time.sleep(args.walk_before_menu_seconds)
                pad.left_joystick(x_value=0, y_value=0)
                pad.update()
                print('WP1355_PAD_ACTION name=walk_right released=1', flush=True)
            pulse(vg.XUSB_BUTTON.XUSB_GAMEPAD_B, 'inventory_open' if menus == 0 else 'inventory_close')
            if menus == 0 and args.select_map_tab:
                # The closed control capture shows the modern UI starts on
                # Inventory, with Map one tab left and L2 as previous-tab.
                time.sleep(.5)
                pad.left_trigger(value=255)
                pad.update()
                print('WP1355_PAD_ACTION name=map_tab pressed=1', flush=True)
                time.sleep(.5)
                pad.left_trigger(value=0)
                pad.update()
                print('WP1355_PAD_ACTION name=map_tab released=1', flush=True)
            menus += 1
    time.sleep(.05)
pad.reset()
pad.update()
print(f'WP1355_PAD_DONE menu_actions={menus} draw_done={int(draw_done)}', flush=True)
