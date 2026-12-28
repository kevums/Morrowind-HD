#!/usr/bin/env python3
"""Select title-menu New Game with guest-acknowledged ViGEm input."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path


FOCUS_SEED = b"phase=focus_seed name=loadgame"
FOCUS_NEW_GAME = b"phase=focus name=newgame"
CLICK_NEW_GAME = b"phase=click name=newgame"
REQUIRED_FOCUS_SEEDS = 2
HANDOFF_SEQUENCES = (*range(1, 28), 32)
HANDOFF_COMPLETE_BYTES = sum(
    len(
        f"OPENMW_PS3_HANDOFF_STAGE schema=1 sequence={sequence} value=0\n".encode()
    )
    for sequence in HANDOFF_SEQUENCES
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tty", type=Path, required=True)
    parser.add_argument("--handoff-marker", type=Path)
    parser.add_argument(
        "--module-root",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / ".cache"
        / "wp1170-vgamepad",
    )
    parser.add_argument("--timeout-seconds", type=int, default=1200)
    parser.add_argument("--pulse-ms", type=int, default=2500)
    parser.add_argument("--confirm-pulse-ms", type=int, default=2500)
    parser.add_argument("--ack-wait-ms", type=int, default=5000)
    parser.add_argument("--device-settle-ms", type=int, default=1500)
    parser.add_argument("--handoff-menu-settle-ms", type=int, default=12000)
    parser.add_argument("--max-attempts", type=int, default=8)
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


def pulse(pad: object, button: object, pulse_ms: int) -> None:
    pad.press_button(button=button)
    pad.update()
    time.sleep(max(pulse_ms, 1) / 1000.0)
    pad.release_button(button=button)
    pad.update()


def wait_for(
    tail: TtyTail, marker: bytes, deadline: float, wait_ms: int = 100
) -> bool:
    while time.monotonic() < deadline:
        if marker in tail.poll():
            return True
        time.sleep(max(wait_ms, 1) / 1000.0)
    return False


def handoff_marker_complete(path: Path) -> bool:
    """Observe sequence 32 without opening a guest-owned live trace."""
    try:
        return path.stat().st_size >= HANDOFF_COMPLETE_BYTES
    except (FileNotFoundError, OSError):
        return False


def main() -> int:
    args = parse_args()
    sys.path.insert(0, str(args.module_root.resolve()))
    import vgamepad as vg  # pylint: disable=import-outside-toplevel

    pad = vg.VX360Gamepad()
    pad.reset()
    pad.update()
    time.sleep(max(args.device_settle_ms, 0) / 1000.0)
    tail = TtyTail(args.tty)
    deadline = time.monotonic() + max(args.timeout_seconds, 1)
    print(
        "WP1180_VGAMEPAD_AUTOSTART_READY "
        f"tty={args.tty.resolve()} offset={tail.offset} "
        f"feedback=guest_tty_or_handoff_marker",
        flush=True,
    )

    handoff_observed = False
    while time.monotonic() < deadline:
        if tail.poll().count(FOCUS_SEED) >= REQUIRED_FOCUS_SEEDS:
            break
        if args.handoff_marker and handoff_marker_complete(args.handoff_marker):
            handoff_observed = True
            break
        time.sleep(0.1)
    else:
        pad.reset()
        pad.update()
        print("WP1180_VGAMEPAD_AUTOSTART_TIMEOUT stage=focus_seed", flush=True)
        return 1

    if handoff_observed:
        time.sleep(max(args.handoff_menu_settle_ms, 0) / 1000.0)
        pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP, args.pulse_ms)
        pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_A, args.confirm_pulse_ms)
        pad.reset()
        pad.update()
        print(
            "WP1180_VGAMEPAD_HANDOFF_FALLBACK_COMPLETE "
            "route=dpad_up_then_a authentic_title_menu=1 "
            "feedback=guest_handoff_marker final_tty_verification_required=1",
            flush=True,
        )
        return 0

    focus_attempt = 0
    for focus_attempt in range(1, max(args.max_attempts, 1) + 1):
        pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP, args.pulse_ms)
        ack_deadline = min(
            deadline,
            time.monotonic() + max(args.ack_wait_ms, 1) / 1000.0,
        )
        if wait_for(tail, FOCUS_NEW_GAME, ack_deadline):
            print(
                "WP1180_VGAMEPAD_FOCUS_ACK "
                f"name=newgame attempt={focus_attempt}",
                flush=True,
            )
            break
    else:
        pad.reset()
        pad.update()
        print("WP1180_VGAMEPAD_AUTOSTART_TIMEOUT stage=focus_ack", flush=True)
        return 1

    click_attempt = 0
    for click_attempt in range(1, max(args.max_attempts, 1) + 1):
        pulse(pad, vg.XUSB_BUTTON.XUSB_GAMEPAD_A, args.confirm_pulse_ms)
        ack_deadline = min(
            deadline,
            time.monotonic() + max(args.ack_wait_ms, 1) / 1000.0,
        )
        if wait_for(tail, CLICK_NEW_GAME, ack_deadline):
            pad.reset()
            pad.update()
            print(
                "WP1180_VGAMEPAD_AUTOSTART_COMPLETE "
                "route=dpad_up_then_a authentic_title_menu=1 "
                f"focus_attempts={focus_attempt} click_attempts={click_attempt}",
                flush=True,
            )
            return 0
    pad.reset()
    pad.update()
    print("WP1180_VGAMEPAD_AUTOSTART_TIMEOUT stage=click_ack", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
