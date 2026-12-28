#!/usr/bin/env python3
"""Hold a neutral virtual controller for a fixture positioned by startup script."""
import argparse
import sys
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-root", type=Path, required=True)
    parser.add_argument("--profile-input", type=Path, required=True)
    parser.add_argument("--profile-output", type=Path, required=True)
    parser.add_argument("--hold-seconds", type=int, default=600)
    parser.add_argument("--draw-after-marker", type=Path,
                        help="Diagnostic only: press draw once after the fresh street readback exists")
    args = parser.parse_args()
    if not 60 <= args.hold_seconds <= 1200:
        parser.error("Hold time must be between 60 and 1200 seconds")
    sys.path.insert(0, str(args.module_root.resolve()))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import vgamepad as vg
    from prepare_rpcs3_virtual_pad_profile import profile_for_user_index, virtual_pad_user_index
    pad = vg.VX360Gamepad()
    pad.reset()
    pad.update()
    index = virtual_pad_user_index(pad)
    with args.profile_output.open("xb") as stream:
        stream.write(profile_for_user_index(args.profile_input.read_bytes(), index))
    print(f"WP1310_IDLE_PAD_READY user_index={index} rpc_pad={index + 1} neutral=1", flush=True)
    deadline = time.monotonic() + args.hold_seconds
    draw_requested = False
    while time.monotonic() < deadline:
        # The runner removes this marker before launching the helper. Checking
        # existence provides a bounded readiness signal without reading a live
        # guest trace or sending input while the saved scene is loading.
        if args.draw_after_marker and not draw_requested and args.draw_after_marker.is_file():
            pad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_X)
            pad.update()
            print(f"WP1330_DRAW_BUTTON pressed=1 readiness={args.draw_after_marker.name}", flush=True)
            time.sleep(1)
            pad.release_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_X)
            pad.update()
            draw_requested = True
            print("WP1330_DRAW_BUTTON released=1", flush=True)
        time.sleep(1)
    print("WP1310_IDLE_PAD_DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
