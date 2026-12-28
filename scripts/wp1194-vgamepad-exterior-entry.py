#!/usr/bin/env python3
"""Keep the first virtual pad present and activate the saved-scene door."""

import argparse
import os
import re
import sys
import time
from pathlib import Path


SEQUENCES = (*range(1, 28), 32)
MIN_HANDOFF_BYTES = sum(
    len(f"OPENMW_PS3_HANDOFF_STAGE schema=1 sequence={n} value=0\n".encode())
    for n in SEQUENCES
)


def fresh_world_marker(path: Path, started_ns: int) -> bool:
    """Require a complete marker written by this run, with submitted geometry."""
    try:
        if path.stat().st_mtime_ns < started_ns:
            return False
        value = path.read_text(encoding="utf-8")
        return (value.endswith("\n")
                and value.startswith("OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 ")
                and re.search(r"\bsubmitted=[1-9][0-9]*\b", value) is not None)
    except OSError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--handoff-marker", type=Path, required=True)
    parser.add_argument("--module-root", type=Path, required=True)
    parser.add_argument("--timeout-seconds", type=int, default=480)
    parser.add_argument("--world-marker", type=Path)
    args = parser.parse_args()

    sys.path.insert(0, str(args.module_root.resolve()))
    import vgamepad as vg

    pad = vg.VX360Gamepad()
    pad.reset()
    pad.update()
    profile_input = os.environ.get("OPENMW_PS3_EXTERIOR_PAD_PROFILE_INPUT")
    profile_output = os.environ.get("OPENMW_PS3_EXTERIOR_PAD_PROFILE_OUTPUT")
    if profile_input or profile_output:
        if not profile_input or not profile_output:
            raise ValueError("Both test pad profile paths are required")
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        from prepare_rpcs3_virtual_pad_profile import profile_for_user_index, virtual_pad_user_index
        index = virtual_pad_user_index(pad)
        profile = profile_for_user_index(Path(profile_input).read_bytes(), index)
        with Path(profile_output).open("xb") as output:
            output.write(profile)
        print(f"WP1307_EXTERIOR_PAD_PROFILE user_index={index} rpc_pad={index + 1}", flush=True)
    started = time.time_ns()
    deadline = time.monotonic() + args.timeout_seconds
    print("WP1194_EXTERIOR_HELPER_READY", flush=True)

    while time.monotonic() < deadline:
        try:
            stat = args.handoff_marker.stat()
            if stat.st_mtime_ns >= started and stat.st_size >= MIN_HANDOFF_BYTES:
                break
        except OSError:
            pass
        time.sleep(0.1)
    else:
        print("WP1194_EXTERIOR_HELPER_HANDOFF_TIMEOUT", flush=True)
        return 1

    # Static PPU interpretation needs roughly 45 seconds to read the fixture and
    # settle the cabin. Keep the same pad alive from launch, then use long Cross
    # presses across a bounded window. A 250 ms pulse was occasionally shorter
    # than RPCS3's effective input sampling interval under a heavily loaded
    # interpreter run. The runner proves the exterior cell from TTY after RPCS3
    # exits rather than attempting to read RPCS3's exclusively locked log.
    if args.world_marker is None:
        time.sleep(35.0)
    else:
        print("WP1296_EXTERIOR_HELPER_WAITING_FOR_NATIVE_WORLD", flush=True)
        while time.monotonic() < deadline:
            if fresh_world_marker(args.world_marker, started):
                print("WP1296_EXTERIOR_HELPER_NATIVE_WORLD_READY", flush=True)
                break
            time.sleep(0.1)
        else:
            print("WP1296_EXTERIOR_HELPER_NATIVE_WORLD_TIMEOUT", flush=True)
            return 1
        time.sleep(5.0)
    attempts = 12
    print(
        "WP1194_EXTERIOR_HELPER_PULSING button=cross "
        f"attempts={attempts} hold_seconds=2.5",
        flush=True,
    )
    for _ in range(attempts):
        pad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
        pad.update()
        time.sleep(2.5)
        pad.release_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
        pad.update()
        time.sleep(2.5)
    print("WP1194_EXTERIOR_HELPER_ROTATING_CAMERA axis=right_x", flush=True)
    pad.right_joystick(x_value=24576, y_value=0)
    pad.update()
    time.sleep(1.5)
    pad.right_joystick(x_value=0, y_value=0)
    pad.update()
    time.sleep(2.0)
    print(
        f"WP1194_EXTERIOR_HELPER_COMPLETE pulses={attempts} camera_rotated=1",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
