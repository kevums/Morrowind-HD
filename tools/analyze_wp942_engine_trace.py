#!/usr/bin/env python3
"""Decode the durable WP-942 OpenMW engine-entry stage trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path


TRACE_RE = re.compile(
    r"^OPENMW_PS3_ENGINE_STAGE schema=(?P<schema>\d+) "
    r"sequence=(?P<sequence>\d+) value=(?P<value>\d+)$"
)
STAGES = {
    1: "handoff_returned",
    2: "wrap_begin",
    3: "application_entered",
    4: "platform_init_complete",
    5: "osg_notify_complete",
    6: "configuration_manager_complete",
    7: "engine_construct_complete",
    8: "recast_configure_complete",
    9: "parse_options_begin",
    10: "parse_options_complete",
    11: "plugin_check_begin",
    12: "plugin_check_complete",
    13: "engine_go_begin",
    14: "engine_go_complete",
    15: "application_return",
    16: "wrap_return",
}


@dataclass(frozen=True)
class Record:
    line: int
    sequence: int
    value: int


def analyze(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    records: list[Record] = []
    malformed: list[dict[str, object]] = []
    for line_number, line in enumerate(raw.decode("utf-8", errors="replace").splitlines(), 1):
        match = TRACE_RE.fullmatch(line.strip())
        if match is None or int(match.group("schema")) != 1:
            malformed.append({"line": line_number, "text": line})
            continue
        records.append(Record(line_number, int(match.group("sequence")), int(match.group("value"))))

    sequences = [record.sequence for record in records]
    strictly_increasing = sequences == sorted(set(sequences))
    starts_after_handoff = bool(sequences) and sequences[0] == 1
    valid = not malformed and starts_after_handoff and strictly_increasing and all(
        record.sequence in STAGES for record in records
    )
    if not valid:
        classification = "invalid_trace"
    elif 13 in sequences:
        classification = "engine_go_reached"
    elif 3 in sequences:
        classification = "run_application_reached"
    else:
        classification = "wrap_application_not_entered"

    decoded = [
        {
            "line": record.line,
            "sequence": record.sequence,
            "stage": STAGES.get(record.sequence, "unknown"),
            "value": record.value,
        }
        for record in records
    ]
    return {
        "schema_version": 1,
        "work_package": "WP-942",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "parser": {
            "valid": valid,
            "line_count": len(raw.decode("utf-8", errors="replace").splitlines()),
            "record_count": len(records),
            "sequences_strictly_increasing": strictly_increasing,
            "starts_after_handoff": starts_after_handoff,
            "malformed_lines": malformed,
        },
        "classification": classification,
        "last_stage": decoded[-1] if decoded else None,
        "records": decoded,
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
