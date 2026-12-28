#!/usr/bin/env python3
"""Decode the durable WP-946 per-subsystem SDL initialization trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


TRACE_RE = re.compile(
    r"^OPENMW_PS3_SDL_INITIALIZATION schema=(?P<schema>\d+) "
    r"sequence=(?P<sequence>\d+) value=(?P<value>\d+)$"
)
STAGES = {
    1: "initialization_begin",
    2: "video_begin",
    3: "video_return",
    4: "joystick_begin",
    5: "joystick_return",
    6: "game_controller_begin",
    7: "game_controller_return",
    8: "sensor_begin",
    9: "sensor_return",
    10: "initialization_complete",
    11: "initialization_failure",
}
BEGIN_CLASSIFICATIONS = {
    2: "video_entered_no_return",
    4: "joystick_entered_no_return",
    6: "game_controller_entered_no_return",
    8: "sensor_entered_no_return",
}
RETURN_CLASSIFICATIONS = {
    3: "video_returned",
    5: "joystick_returned",
    7: "game_controller_returned",
    9: "sensor_returned",
}


def _signed_u32(value: int) -> int:
    return value - (1 << 32) if value & (1 << 31) else value


def analyze(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    records: list[dict[str, object]] = []
    malformed: list[dict[str, object]] = []
    for line_number, line in enumerate(raw.decode("utf-8", errors="replace").splitlines(), 1):
        match = TRACE_RE.fullmatch(line.strip())
        if match is None or int(match.group("schema")) != 1:
            malformed.append({"line": line_number, "text": line})
            continue
        sequence = int(match.group("sequence"))
        value = int(match.group("value"))
        records.append(
            {
                "line": line_number,
                "sequence": sequence,
                "stage": STAGES.get(sequence, "unknown"),
                "value": value,
                "signed_value": _signed_u32(value),
            }
        )

    sequences = [int(record["sequence"]) for record in records]
    failure_terminal = bool(sequences) and sequences[-1] == 11
    ordered_prefix = sequences[:-1] if failure_terminal else sequences
    starts_at_initialization = bool(sequences) and sequences[0] == 1
    ordered = ordered_prefix == list(range(1, len(ordered_prefix) + 1))
    valid = (
        not malformed
        and starts_at_initialization
        and ordered
        and all(sequence in STAGES for sequence in sequences)
        and (not failure_terminal or 11 not in sequences[:-1])
    )

    last_sequence = sequences[-1] if sequences else None
    if not valid:
        classification = "invalid_trace"
    elif failure_terminal:
        classification = "subsystem_returned_failure"
    elif last_sequence == 10:
        classification = "all_subsystems_initialized"
    elif last_sequence in BEGIN_CLASSIFICATIONS:
        classification = BEGIN_CLASSIFICATIONS[last_sequence]
    elif last_sequence in RETURN_CLASSIFICATIONS:
        classification = RETURN_CLASSIFICATIONS[last_sequence]
    else:
        classification = "initialization_entered"

    return {
        "schema_version": 1,
        "work_package": "WP-946",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "parser": {
            "valid": valid,
            "line_count": len(raw.decode("utf-8", errors="replace").splitlines()),
            "record_count": len(records),
            "starts_at_initialization": starts_at_initialization,
            "stages_ordered": ordered,
            "malformed_lines": malformed,
        },
        "classification": classification,
        "failed_subsystem_flag": (
            int(records[-1]["value"]) if failure_terminal else None
        ),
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
