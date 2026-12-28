#!/usr/bin/env python3
"""Keep a virtual pad present and activate the focused shipwreck door."""

import argparse
import sys
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tty-log", type=Path, required=True)
    parser.add_argument("--module-root", type=Path, required=True)
    parser.add_argument("--timeout-seconds", type=int, default=480)
    args = parser.parse_args()

    sys.path.insert(0, str(args.module_root.resolve()))
    import vgamepad as vg

    pad = vg.VX360Gamepad()
    pad.reset()
    pad.update()
    offset = args.tty_log.stat().st_size if args.tty_log.exists() else 0
    recent = ""
    deadline = time.monotonic() + args.timeout_seconds
    print(f"WP1192_EXTERIOR_HELPER_READY tty={args.tty_log} offset={offset}", flush=True)
    while time.monotonic() < deadline:
        try:
            size = args.tty_log.stat().st_size
            if size < offset:
                offset = 0
                recent = ""
            if size > offset:
                with args.tty_log.open("r", encoding="utf-8", errors="replace") as stream:
                    stream.seek(offset)
                    recent = (recent + stream.read())[-131072:]
                    offset = stream.tell()
                if ("cell_type=interior cell=Unknown Shipwreck, Cabin" in recent
                        and "focus=in_de_ship_cabindoor" in recent):
                    print("WP1192_EXTERIOR_HELPER_FOCUS target=in_de_ship_cabindoor", flush=True)
                    time.sleep(1.0)
                    for attempt in range(1, 21):
                        pad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
                        pad.update()
                        time.sleep(0.25)
                        pad.release_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
                        pad.update()
                        pulse_deadline = time.monotonic() + 1.0
                        while time.monotonic() < pulse_deadline:
                            try:
                                size = args.tty_log.stat().st_size
                                if size < offset:
                                    offset = 0
                                    recent = ""
                                if size > offset:
                                    with args.tty_log.open(
                                            "r", encoding="utf-8", errors="replace"
                                    ) as stream:
                                        stream.seek(offset)
                                        recent = (recent + stream.read())[-131072:]
                                        offset = stream.tell()
                                if ("cell_type=exterior" in recent
                                        and "grid_x=16 grid_y=4" in recent):
                                    print(
                                        f"WP1192_EXTERIOR_HELPER_COMPLETE attempts={attempt}",
                                        flush=True,
                                    )
                                    return 0
                            except OSError:
                                pass
                            time.sleep(0.1)
                    print("WP1192_EXTERIOR_HELPER_NO_TRANSITION attempts=20", flush=True)
                    return 1
        except OSError:
            pass
        time.sleep(0.1)
    print("WP1192_EXTERIOR_HELPER_TIMEOUT", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
