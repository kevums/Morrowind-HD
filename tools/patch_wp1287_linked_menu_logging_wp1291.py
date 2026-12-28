#!/usr/bin/env python3
"""Retag the tested WP1287 linked ELF for the WP1291 clean-menu test."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


EXPECTED_INPUT_SHA256 = (
    "c1ad08b9011afde0149f6ba6d06dab6e632d239f9631fe9a1562b6c0ba764d53"
)

# WP1287 is already stripped and sprxlinked.  These equal-length substitutions
# change only persistent-state and durable-log names, leaving code and layout
# untouched.  Starting from the recorded linked image avoids trusting mutable
# raw build intermediates.
REPLACEMENTS = (
    ("OPENMWPS3-W1287", "OPENMWPS3-W1291", 1),
    (
        "wp1287-frame-packed-hardware-request.ignore0",
        "wp1291-frame-packed-hardware-request.ignore0",
        1,
    ),
    (
        "wp1287-1080p-side-by-side-ignore0.enabled",
        "wp1291-1080p-side-by-side-ignore0.enabled",
        1,
    ),
    ("openmw_ps3_w1287_entry.txt", "openmw_ps3_w1291_entry.txt", 1),
    (
        "openmw_ps3_w1287_startup_trace.txt",
        "openmw_ps3_w1291_startup_trace.txt",
        1,
    ),
    (
        "openmw_ps3_w1287_handoff_trace.txt",
        "openmw_ps3_w1291_handoff_trace.txt",
        1,
    ),
    (
        "openmw_ps3_w1287_engine_constructor_trace.txt",
        "openmw_ps3_w1291_engine_constructor_trace.txt",
        1,
    ),
    (
        "openmw_ps3_w1287_sdl_initialization_trace.txt",
        "openmw_ps3_w1291_sdl_initialization_trace.txt",
        1,
    ),
    (
        "openmw_ps3_w1287_combined_load.txt",
        "openmw_ps3_w1291_combined_load.txt",
        2,
    ),
    (
        "openmw_ps3_wp1287_installed_runtime_root.txt",
        "openmw_ps3_wp1291_installed_runtime_root.txt",
        1,
    ),
    ("openmw_ps3_w1287_rsx_sink.txt", "openmw_ps3_w1291_rsx_sink.txt", 1),
    (
        "openmw_ps3_w1287_frame_lifecycle.txt",
        "openmw_ps3_w1291_frame_lifecycle.txt",
        1,
    ),
    (
        "openmw_ps3_w1287_pregame_handoff.txt",
        "openmw_ps3_w1291_pregame_handoff.txt",
        1,
    ),
    (
        "openmw_ps3_w1287_rsx_init_trace.txt",
        "openmw_ps3_w1291_rsx_init_trace.txt",
        1,
    ),
    (
        "openmw_ps3_w1287_video_transition_trace.txt",
        "openmw_ps3_w1291_video_transition_trace.txt",
        1,
    ),
    (
        "openmw_ps3_w1287_video_confirmation_trace.txt",
        "openmw_ps3_w1291_video_confirmation_trace.txt",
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
        raise FileExistsError("refusing to replace WP1291 output")
    data = source.read_bytes()
    if sha256(data) != EXPECTED_INPUT_SHA256:
        raise ValueError("WP1287 linked ELF drifted")

    records = []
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
        records.append(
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
        "work_package": "WP-1291-MAIN-MENU-LOG-ISOLATION",
        "input": source.as_posix(),
        "input_sha256": EXPECTED_INPUT_SHA256,
        "output": output.as_posix(),
        "output_sha256": sha256(data),
        "bytes": len(data),
        "source_linked_and_sprxlinked": True,
        "code_bytes_changed": False,
        "layout_changed": False,
        "replacements": records,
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
