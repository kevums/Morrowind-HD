#!/usr/bin/env python3
"""Neutral external pad and bounded capture request; never read guest state."""
import argparse
from pathlib import Path
import sys
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stop-file', type=Path, required=True)
    parser.add_argument('--profile-input', type=Path, required=True)
    parser.add_argument('--profile-output', type=Path, required=True)
    parser.add_argument('--capture-ready', type=Path, required=True)
    parser.add_argument('--command-directory', type=Path, required=True)
    parser.add_argument('--observation-stop', type=Path, required=True)
    parser.add_argument('--hold-seconds', type=int, required=True)
    parser.add_argument('--capture-seconds', type=int, required=True)
    args = parser.parse_args()
    assert 60 <= args.capture_seconds < args.hold_seconds <= 720
    assert not args.capture_ready.exists() and not args.observation_stop.exists()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.cache/wp1170-vgamepad'))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
    import vgamepad as vg
    from prepare_rpcs3_virtual_pad_profile import profile_for_user_index, virtual_pad_user_index
    pad = vg.VX360Gamepad()
    pad.reset(); pad.update()
    start = time.monotonic()
    index = virtual_pad_user_index(pad)
    with args.profile_output.open('xb') as stream:
        stream.write(profile_for_user_index(args.profile_input.read_bytes(), index))
    print(f'WP1371_VGAMEPAD_READY user_index={index} neutral=1', flush=True)
    captured = False
    try:
        while time.monotonic() - start < args.hold_seconds and not args.stop_file.exists():
            elapsed = time.monotonic() - start
            if not captured and elapsed >= args.capture_seconds:
                with args.capture_ready.open('xb') as stream:
                    stream.write(b'WP1371 external menu framebuffer capture request\n')
                captured = True
                print(f'WP1371_NATIVE_CAPTURE_REQUEST elapsed={elapsed:.3f} guest_reads=0', flush=True)
            time.sleep(.05)
    finally:
        pad.reset(); pad.update()
    print(f'WP1371_VGAMEPAD_DONE capture={int(captured)} neutral=1', flush=True)
    return 0 if captured else 1


if __name__ == '__main__':
    sys.exit(main())
