#!/usr/bin/env python3
"""Create the WP1287 WP1214-image video-state/logging diagnostic ELF."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


EXPECTED_INPUT_SHA256 = (
    "8b9b59cc17ba0c241bcf0abce6609bf7de48013e73a3e74b4d426744a224f9e7"
)

# Every replacement is deliberately equal-length. This preserves the exact
# WP1214 executable layout and code while isolating persistent PS3 state and
# giving each durable trace a WP1287-specific path that cannot be stale.
REPLACEMENTS = (
    ("OPENMWPS3-INPUT", "OPENMWPS3-W1287", 1),
    (
        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
        "wp1204-frame-packed-hardware-request.enabled",
        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
        "wp1287-frame-packed-hardware-request.ignore0",
        1,
    ),
    (
        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
        "wp1205-1080p-side-by-side-request.enabled",
        "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
        "wp1287-1080p-side-by-side-ignore0.enabled",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_entry.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_startup_trace.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_handoff_trace.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp944_engine_constructor_trace.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_engine_constructor_trace.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp946_sdl_initialization_trace.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_sdl_initialization_trace.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp665_combined_load.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_combined_load.txt",
        2,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt",
        "/dev_hdd0/tmp/openmw_ps3_wp1287_installed_runtime_root.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_rsx_sink.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp480_frame_lifecycle.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_frame_lifecycle.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp495_pregame_handoff.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_pregame_handoff.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_rsx_init_trace.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp938_video_transition_trace.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_video_transition_trace.txt",
        1,
    ),
    (
        "/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt",
        "/dev_hdd0/tmp/openmw_ps3_w1287_video_confirmation_trace.txt",
        1,
    ),
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    source = args.input.resolve(strict=True)
    output = args.output.resolve()
    report = args.report.resolve()
    if output.exists() or report.exists():
        raise FileExistsError("refusing to replace WP1287 output")
    data = source.read_bytes()
    if sha256(data) != EXPECTED_INPUT_SHA256:
        raise ValueError("WP1214 raw ELF drifted")

    replacement_records = []
    for old_text, new_text, expected_count in REPLACEMENTS:
        old = old_text.encode("ascii")
        new = new_text.encode("ascii")
        if len(old) != len(new):
            raise AssertionError(f"replacement length mismatch: {old_text}")
        count = data.count(old)
        if count != expected_count:
            raise ValueError(
                f"unexpected replacement count for {old_text}: {count}"
            )
        if data.count(new) != 0:
            raise ValueError(f"replacement already present: {new_text}")
        data = data.replace(old, new)
        replacement_records.append(
            {
                "old": old_text,
                "new": new_text,
                "bytes": len(old),
                "occurrences": count,
            }
        )

    for old_text, new_text, _ in REPLACEMENTS:
        if old_text.encode("ascii") in data:
            raise AssertionError(f"old key remains: {old_text}")
        if new_text.encode("ascii") not in data:
            raise AssertionError(f"new key missing: {new_text}")

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    result = {
        "schema_version": 1,
        "work_package": "WP-1287-VIDEO-STATE-LOGGING-ISOLATION",
        "input": source.as_posix(),
        "input_sha256": EXPECTED_INPUT_SHA256,
        "output": output.as_posix(),
        "output_sha256": sha256(data),
        "bytes": len(data),
        "code_bytes_changed": False,
        "layout_changed": False,
        "replacements": replacement_records,
    }
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
