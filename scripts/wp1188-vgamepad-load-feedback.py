#!/usr/bin/env python3
"""Load the bundled save through the authentic PS3 title menu with TTY feedback."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path


FOCUS_SEED = b"phase=focus_seed name=loadgame"
FOCUS_LOAD = b"phase=focus name=loadgame"
FOCUS_NEW_GAME = b"phase=focus name=newgame"
DIALOG_READY = b"phase=dialog_ready saving=0"
SAVE_READ = b"Reading save file Autosave.omwsave"
HANDOFF_SEQUENCES = (*range(1, 28), 32)
HANDOFF_COMPLETE_BYTES = sum(
    len(f"OPENMW_PS3_HANDOFF_STAGE schema=1 sequence={sequence} value=0\n".encode())
    for sequence in HANDOFF_SEQUENCES
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tty", type=Path, required=True)
    parser.add_argument("--handoff-marker", type=Path, required=True)
    parser.add_argument(
        "--module-root",
        type=Path,
        default=Path(__file__).resolve().parents[1] / ".cache" / "wp1170-vgamepad",
    )
    parser.add_argument("--timeout-seconds", type=int, default=360)
    parser.add_argument("--pulse-ms", type=int, default=2500)
    parser.add_argument("--menu-settle-ms", type=int, default=12000)
    parser.add_argument("--dialog-settle-ms", type=int, default=12000)
    return parser.parse_args()


class TtyTail:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.offset = path.stat().st_size if path.is_file() else 0
        self.buffer = b""

    def poll(self) -> bytes:
        if not self.path.is_file():
            return self.buffer
        try:
            size = self.path.stat().st_size
            if size < self.offset:
                self.offset = 0
                self.buffer = b""
            if size > self.offset:
                with self.path.open("rb") as stream:
                    stream.seek(self.offset)
                    self.buffer = (self.buffer + stream.read())[-1048576:]
                    self.offset = stream.tell()
        except PermissionError:
            pass
        return self.buffer


def wait_for(tail: TtyTail, marker: bytes, deadline: float, count: int = 1) -> bool:
    while time.monotonic() < deadline:
        if tail.poll().count(marker) >= count:
            return True
        time.sleep(0.1)
    return False


def pulse(pad: object, button: object, pulse_ms: int) -> None:
    pad.press_button(button=button)
    pad.update()
    time.sleep(max(pulse_ms, 1) / 1000.0)
    pad.release_button(button=button)
    pad.update()


def wait_for_handoff(path: Path, deadline: float, started_ns: int) -> bool:
    while time.monotonic() < deadline:
        try:
            stat = path.stat()
            if stat.st_mtime_ns >= started_ns and stat.st_size >= HANDOFF_COMPLETE_BYTES:
                return True
        except OSError:
            pass
        time.sleep(0.1)
    return False


def main() -> int:
    args = parse_args()
    sys.path.insert(0, str(args.module_root.resolve()))
    import vgamepad as vg  # pylint: disable=import-outside-toplevel

    pad = vg.VX360Gamepad()
    pad.reset()
    pad.update()
    started_ns = time.time_ns()
    tail = TtyTail(args.tty)
    deadline = time.monotonic() + max(args.timeout_seconds, 1)
    print(f"WP1188_LOAD_HELPER_READY tty={args.tty.resolve()} offset={tail.offset}", flush=True)

    if not wait_for_handoff(args.handoff_marker, deadline, started_ns):
        print("WP1188_LOAD_HELPER_TIMEOUT stage=handoff", flush=True)
        return 1
    print("WP1188_LOAD_HELPER_ACK stage=handoff", flush=True)
    time.sleep(max(args.menu_settle_ms, 0) / 1000.0)
    # Load is seeded. A transient pregame D-pad event can displace it to New Game;
    # correct only when the TTY proves that focus change happened after the seed.
    menu_trace = tail.poll()
    load_position = max(menu_trace.rfind(FOCUS_SEED), menu_trace.rfind(FOCUS_LOAD))
    new_game_position = menu_trace.rfind(FOCUS_NEW_GAME)
    if new_game_position > load_position:
        pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN, args.pulse_ms)
        time.sleep(2.0)
        print("WP1188_LOAD_HELPER_CORRECTED focus=newgame target=loadgame", flush=True)
    else:
        print("WP1188_LOAD_HELPER_FOCUS target=loadgame correction=0", flush=True)
    pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_A, args.pulse_ms)
    time.sleep(max(args.dialog_settle_ms, 0) / 1000.0)
    pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_A, args.pulse_ms)
    pad.reset()
    pad.update()
    print("WP1188_LOAD_HELPER_COMPLETE route=focused_load_then_autosave feedback=handoff_and_focus final_tty_verification_required=1", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
