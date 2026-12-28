#!/usr/bin/env python3
"""Decode the durable WP-948 SDL video-initialization trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


TRACE_RE = re.compile(
    r"^OPENMW_PS3_SDL_VIDEO schema=(?P<schema>\d+) "
    r"sequence=(?P<sequence>\d+) value=(?P<value>-?\d+)$"
)
STAGES = {
    1: "video_init_enter",
    2: "events_init_return",
    3: "keyboard_core_init_return",
    4: "mouse_pre_init_return",
    5: "touch_init_return",
    6: "video_device_created",
    7: "tls_created",
    8: "driver_init_begin",
    9: "psl1ght_driver_enter",
    10: "driver_data_allocated",
    11: "system_events_begin",
    12: "sysutil_callback_return",
    13: "keyboard_device_begin",
    14: "keyboard_device_return",
    15: "mouse_device_begin",
    16: "mouse_device_return",
    17: "system_events_complete",
    18: "modes_begin",
    19: "native_display_hook_return",
    20: "native_display_dimensions",
    21: "sdl_display_add_return",
    22: "modes_complete",
    23: "driver_modes_returned",
    24: "psl1ght_driver_complete",
    25: "driver_init_return",
    26: "display_count_verified",
    27: "screensaver_complete",
    28: "text_input_begin",
    29: "text_input_complete",
    30: "mouse_post_init_complete",
    31: "video_init_complete",
}


def analyze(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    decoded = raw.decode("utf-8", errors="replace")
    records: list[dict[str, object]] = []
    malformed: list[dict[str, object]] = []
    for line_number, line in enumerate(decoded.splitlines(), 1):
        match = TRACE_RE.fullmatch(line.strip())
        if match is None or int(match.group("schema")) != 1:
            malformed.append({"line": line_number, "text": line})
            continue
        sequence = int(match.group("sequence"))
        records.append(
            {
                "line": line_number,
                "sequence": sequence,
                "stage": STAGES.get(sequence, "unknown"),
                "value": int(match.group("value")),
            }
        )

    sequences = [int(record["sequence"]) for record in records]
    starts_at_video_init = bool(sequences) and sequences[0] == 1
    exact_prefix = sequences == list(range(1, len(sequences) + 1))
    valid = (
        not malformed
        and starts_at_video_init
        and exact_prefix
        and all(sequence in STAGES for sequence in sequences)
    )

    last_sequence = sequences[-1] if sequences else None
    if not valid:
        classification = "invalid_trace"
    elif last_sequence == 31:
        classification = "video_initialization_completed"
    else:
        classification = f"{STAGES[last_sequence]}_no_next_stage"

    native_dimensions = None
    if len(records) >= 20 and records[19]["sequence"] == 20:
        packed = int(records[19]["value"])
        native_dimensions = {"width": packed >> 16, "height": packed & 0xFFFF}

    return {
        "schema_version": 1,
        "work_package": "WP-948",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "parser": {
            "valid": valid,
            "line_count": len(decoded.splitlines()),
            "record_count": len(records),
            "starts_at_video_init": starts_at_video_init,
            "stages_are_exact_prefix": exact_prefix,
            "malformed_lines": malformed,
        },
        "classification": classification,
        "native_dimensions": native_dimensions,
        "last_stage": records[-1] if records else None,
        "records": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    if not args.trace.is_file():
        parser.error(f"trace is not a file: {args.trace}")
    result = analyze(args.trace)
    if args.output is not None:
        args.output.write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    print(json.dumps(result, indent=2 if args.pretty else None, sort_keys=not args.pretty))
    return 0 if result["parser"]["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
