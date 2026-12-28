#!/usr/bin/env python3
"""Decode the durable WP-944 OpenMW engine-constructor trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


TRACE_RE = re.compile(
    r"^OPENMW_PS3_ENGINE_CONSTRUCTOR schema=(?P<schema>\d+) "
    r"sequence=(?P<sequence>\d+) value=(?P<value>\d+)$"
)
STAGES = {
    1: "allocation_begin",
    2: "first_member_begin",
    3: "environment_complete",
    4: "depth_operation_begin",
    5: "depth_operation_complete",
    6: "color_operation_complete",
    7: "body_entered",
    8: "hints_complete",
    9: "flags_ready",
    10: "was_init_complete",
    11: "main_ready_complete",
    12: "sdl_init_begin",
    13: "sdl_init_return",
    14: "constructor_complete",
    15: "allocation_complete",
    16: "allocation_exception",
}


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
        records.append(
            {
                "line": line_number,
                "sequence": sequence,
                "stage": STAGES.get(sequence, "unknown"),
                "value": int(match.group("value")),
            }
        )

    sequences = [int(record["sequence"]) for record in records]
    starts_at_allocation = bool(sequences) and sequences[0] == 1
    exception_terminal = bool(sequences) and sequences[-1] == 16
    ordered = sequences == sorted(set(sequences)) or (
        exception_terminal
        and sequences[:-1] == sorted(set(sequences[:-1]))
        and 16 not in sequences[:-1]
    )
    valid = (
        not malformed
        and starts_at_allocation
        and ordered
        and all(sequence in STAGES for sequence in sequences)
    )

    if not valid:
        classification = "invalid_trace"
    elif exception_terminal:
        classification = "constructor_exception"
    elif 15 in sequences:
        classification = "constructor_allocation_completed"
    elif 13 in sequences:
        classification = "sdl_init_returned"
    elif 12 in sequences:
        classification = "sdl_init_entered_no_return"
    elif 7 in sequences:
        classification = "constructor_body_reached"
    elif 2 in sequences:
        classification = "member_initialization_reached"
    else:
        classification = "allocation_started"

    sdl_return = next(
        (int(record["value"]) for record in records if record["sequence"] == 13),
        None,
    )
    return {
        "schema_version": 1,
        "work_package": "WP-944",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "parser": {
            "valid": valid,
            "line_count": len(raw.decode("utf-8", errors="replace").splitlines()),
            "record_count": len(records),
            "starts_at_allocation": starts_at_allocation,
            "stages_ordered": ordered,
            "malformed_lines": malformed,
        },
        "classification": classification,
        "sdl_init_result_unsigned": sdl_return,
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
