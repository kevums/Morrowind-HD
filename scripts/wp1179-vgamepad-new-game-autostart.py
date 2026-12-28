#!/usr/bin/env python3
"""Select native-menu New Game as soon as RPCS3 seeds Load focus."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path


FOCUS_MARKER = b"phase=focus_seed name=loadgame"
REQUIRED_FOCUS_MARKERS = 2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tty", type=Path, required=True)
    parser.add_argument(
        "--module-root",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / ".cache"
        / "wp1170-vgamepad",
    )
    parser.add_argument("--timeout-seconds", type=int, default=900)
    parser.add_argument("--pulse-ms", type=int, default=1500)
    parser.add_argument("--confirm-pulse-ms", type=int, default=500)
    parser.add_argument("--device-settle-ms", type=int, default=1500)
    parser.add_argument("--read-existing", action="store_true")
    return parser.parse_args()


def pulse(pad: object, button: object, pulse_ms: int) -> None:
    pad.press_button(button=button)
    pad.update()
    time.sleep(max(pulse_ms, 1) / 1000.0)
    pad.release_button(button=button)
    pad.update()


def main() -> int:
    args = parse_args()
    sys.path.insert(0, str(args.module_root.resolve()))
    import vgamepad as vg  # pylint: disable=import-outside-toplevel

    pad = vg.VX360Gamepad()
    pad.reset()
    pad.update()
    time.sleep(max(args.device_settle_ms, 0) / 1000.0)
    offset = (
        0
        if args.read_existing
        else args.tty.stat().st_size if args.tty.is_file() else 0
    )
    buffer = b""
    deadline = time.monotonic() + max(args.timeout_seconds, 1)
    print(
        "WP1179_VGAMEPAD_AUTOSTART_READY "
        f"tty={args.tty.resolve()} offset={offset}",
        flush=True,
    )
    while time.monotonic() < deadline:
        if args.read_existing:
            marker = subprocess.run(
                ["rg", "-c", "--fixed-strings", FOCUS_MARKER.decode(), str(args.tty)],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            marker_count = int(marker.stdout.strip() or b"0") if marker.returncode == 0 else 0
            if marker_count >= REQUIRED_FOCUS_MARKERS:
                pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP, args.pulse_ms)
                time.sleep(2.0)
                pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_A, args.confirm_pulse_ms)
                pad.reset()
                pad.update()
                print(
                    "WP1179_VGAMEPAD_AUTOSTART_COMPLETE "
                    "route=dpad_up_then_a authentic_title_menu=1",
                    flush=True,
                )
                return 0
        if not args.tty.is_file():
            time.sleep(0.1)
            continue
        size = args.tty.stat().st_size
        if size < offset:
            offset = 0
            buffer = b""
        if size > offset:
            try:
                with args.tty.open("rb") as stream:
                    stream.seek(offset)
                    buffer = (buffer + stream.read())[-1048576:]
                    offset = stream.tell()
            except PermissionError:
                time.sleep(0.1)
                continue
            if buffer.count(FOCUS_MARKER) >= REQUIRED_FOCUS_MARKERS:
                pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP, args.pulse_ms)
                time.sleep(2.0)
                pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_A, args.confirm_pulse_ms)
                pad.reset()
                pad.update()
                print(
                    "WP1179_VGAMEPAD_AUTOSTART_COMPLETE "
                    "route=dpad_up_then_a authentic_title_menu=1",
                    flush=True,
                )
                return 0
        time.sleep(0.1)
    pad.reset()
    pad.update()
    print("WP1179_VGAMEPAD_AUTOSTART_TIMEOUT", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
