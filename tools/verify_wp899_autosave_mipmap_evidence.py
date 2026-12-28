#!/usr/bin/env python3
"""Verify a WP-899 forced single-player autosave RPCS3 transcript."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


REQUESTED = re.compile(
    r"OPENMW_PS3_WP899_AUTOSAVE schema=1 stage=requested frame=(\d+)"
)
COMPLETE = re.compile(
    r"OPENMW_PS3_WP899_AUTOSAVE schema=1 stage=complete frame=(\d+)"
)
SCREENSHOT = "Making a screenshot for saved game 'Autosave'"
WRITING = "Writing saved game 'Autosave' for character 'player'"
SAVED = re.compile(r"'Autosave' is saved in [0-9.]+ms")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify(evidence_dir: Path) -> dict[str, object]:
    evidence_dir = evidence_dir.resolve(strict=True)
    result_path = evidence_dir / "result.json"
    tty_path = evidence_dir / "TTY.log"
    rpcs3_path = evidence_dir / "RPCS3.log"
    result = json.loads(result_path.read_text(encoding="utf-8-sig"))
    tty = tty_path.read_text(encoding="utf-8", errors="replace")
    rpcs3 = rpcs3_path.read_text(encoding="utf-8", errors="replace")

    requested = list(REQUESTED.finditer(tty))
    complete = list(COMPLETE.finditer(tty))
    screenshot_at = tty.find(SCREENSHOT)
    writing_at = tty.find(WRITING)
    saved = SAVED.search(tty)
    ordered = (
        len(requested) == 1
        and len(complete) == 1
        and screenshot_at >= 0
        and writing_at >= 0
        and saved is not None
        and requested[0].start()
        < screenshot_at
        < writing_at
        < saved.start()
        < complete[0].start()
    )
    same_frame = (
        len(requested) == 1
        and len(complete) == 1
        and requested[0].group(1) == complete[0].group(1)
    )
    runtime_gate = all(
        (
            result.get("passed") is True,
            result.get("process_alive_after_grace") is True,
            result.get("fatal_lines") == 0,
            result.get("expected_session_mode") == "SinglePlayer",
            result.get("single_player_skipped_network") is True,
            result.get("owned_goty_all_masters_loaded") is True,
            result.get("cell_activation_observed") is True,
            result.get("native_world_readback_passed") is True,
        )
    )
    no_access_violation = "VM: Access violation" not in rpcs3
    passed = ordered and same_frame and runtime_gate and no_access_violation

    evidence_names = (
        "TTY.log",
        "RPCS3.log",
        "result.json",
        "guest-native-world-frame.ppm",
        "guest-native-world-readback.txt",
        "guest-native-world-present-trace.txt",
    )
    hashes = {
        name: sha256_file(evidence_dir / name)
        for name in evidence_names
        if (evidence_dir / name).is_file()
    }
    return {
        "schema_version": 1,
        "work_package": "WP-899",
        "passed": passed,
        "requested_count": len(requested),
        "complete_count": len(complete),
        "requested_frame": int(requested[0].group(1)) if requested else None,
        "complete_frame": int(complete[0].group(1)) if complete else None,
        "same_frame": same_frame,
        "autosave_sequence_ordered": ordered,
        "runtime_gate_passed": runtime_gate,
        "access_violation_absent": no_access_violation,
        "physical_hardware_claimed": False,
        "evidence_sha256": hashes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.evidence_dir)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
