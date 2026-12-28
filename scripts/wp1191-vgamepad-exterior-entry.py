#!/usr/bin/env python3
"""Keep a virtual pad present and activate the focused shipwreck door."""
import argparse, sys, time
from pathlib import Path

SEQUENCES = (*range(1, 28), 32)
MIN_BYTES = sum(len(f"OPENMW_PS3_HANDOFF_STAGE schema=1 sequence={n} value=0\n".encode()) for n in SEQUENCES)

def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("--handoff-marker",type=Path,required=True); p.add_argument("--module-root",type=Path,required=True); p.add_argument("--timeout-seconds",type=int,default=480); a=p.parse_args()
    sys.path.insert(0,str(a.module_root.resolve())); import vgamepad as vg
    pad=vg.VX360Gamepad(); pad.reset(); pad.update(); started=time.time_ns(); deadline=time.monotonic()+a.timeout_seconds
    print("WP1191_EXTERIOR_HELPER_READY",flush=True)
    while time.monotonic()<deadline:
        try:
            s=a.handoff_marker.stat()
            if s.st_mtime_ns>=started and s.st_size>=MIN_BYTES: break
        except OSError: pass
        time.sleep(.1)
    else: return 1
    time.sleep(30)
    pad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A); pad.update(); time.sleep(2.5)
    pad.release_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A); pad.update(); time.sleep(5)
    print("WP1191_EXTERIOR_HELPER_COMPLETE",flush=True); return 0
if __name__ == "__main__": raise SystemExit(main())
