#!/usr/bin/env python3
"""Keep one ViGEm Xbox pad alive and pulse buttons on stdin commands."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--module-root",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / ".cache"
        / "wp1170-vgamepad",
    )
    parser.add_argument("--pulse-ms", type=int, default=220)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    sys.path.insert(0, str(args.module_root.resolve()))

    import vgamepad as vg  # pylint: disable=import-outside-toplevel

    buttons = {
        "a": vg.XUSB_BUTTON.XUSB_GAMEPAD_A,
        "b": vg.XUSB_BUTTON.XUSB_GAMEPAD_B,
        "x": vg.XUSB_BUTTON.XUSB_GAMEPAD_X,
        "y": vg.XUSB_BUTTON.XUSB_GAMEPAD_Y,
        "start": vg.XUSB_BUTTON.XUSB_GAMEPAD_START,
        "back": vg.XUSB_BUTTON.XUSB_GAMEPAD_BACK,
        "up": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP,
        "down": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN,
        "left": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_LEFT,
        "right": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_RIGHT,
        "lb": vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER,
        "rb": vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER,
    }
    axes = {
        "ls_left": (-32768, 0),
        "ls_right": (32767, 0),
        "ls_down": (0, -32768),
        "ls_up": (0, 32767),
    }

    pad = vg.VX360Gamepad()
    pad.reset()
    pad.update()
    print(
        "WP1170_VGAMEPAD_READY "
        f"module_root={args.module_root.resolve()} pulse_ms={args.pulse_ms}",
        flush=True,
    )

    for raw_line in sys.stdin:
        command_line = raw_line.strip().lower()
        if not command_line:
            continue
        if command_line in {"quit", "exit"}:
            break
        parts = command_line.split()
        action = "pulse" if len(parts) == 1 else parts[0]
        command = parts[-1]
        if command not in buttons and command not in axes:
            print(f"WP1170_VGAMEPAD_UNKNOWN command={command}", flush=True)
            continue

        if command in axes:
            x_value, y_value = axes[command]
            if action == "press":
                pad.left_joystick(x_value=x_value, y_value=y_value)
                pad.update()
                print(f"WP1170_VGAMEPAD_PRESS command={command}", flush=True)
                continue
            if action == "release":
                pad.left_joystick(x_value=0, y_value=0)
                pad.update()
                print(f"WP1170_VGAMEPAD_RELEASE command={command}", flush=True)
                continue
            if action != "pulse":
                print(f"WP1170_VGAMEPAD_UNKNOWN action={action}", flush=True)
                continue
            pad.left_joystick(x_value=x_value, y_value=y_value)
            pad.update()
            time.sleep(max(args.pulse_ms, 1) / 1000.0)
            pad.left_joystick(x_value=0, y_value=0)
            pad.update()
            print(f"WP1170_VGAMEPAD_PULSE command={command}", flush=True)
            continue

        button = buttons[command]
        if action == "press":
            pad.press_button(button=button)
            pad.update()
            print(f"WP1170_VGAMEPAD_PRESS command={command}", flush=True)
            continue
        if action == "release":
            pad.release_button(button=button)
            pad.update()
            print(f"WP1170_VGAMEPAD_RELEASE command={command}", flush=True)
            continue
        if action != "pulse":
            print(f"WP1170_VGAMEPAD_UNKNOWN action={action}", flush=True)
            continue

        pad.press_button(button=button)
        pad.update()
        time.sleep(max(args.pulse_ms, 1) / 1000.0)
        pad.release_button(button=button)
        pad.update()
        print(f"WP1170_VGAMEPAD_PULSE command={command}", flush=True)

    pad.reset()
    pad.update()
    print("WP1170_VGAMEPAD_STOPPED", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
