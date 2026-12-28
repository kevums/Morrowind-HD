#!/usr/bin/env python3
"""Decode WP951-WP954 parse-options stage and fatal-exception traces."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


TRACE_RE = re.compile(
    r"^OPENMW_PS3_PARSE_OPTIONS schema=(?P<schema>\d+) "
    r"variant=(?P<variant>\d+) sequence=(?P<sequence>\d+) "
    r"value=(?P<value>\d+)$"
)
EXCEPTION_RE = re.compile(
    r"^OPENMW_PS3_EXCEPTION schema=(?P<schema>\d+) "
    r"variant=(?P<variant>\d+) bytes=(?P<bytes>\d+)$"
)
STAGES = {
    1: "begin",
    2: "description_complete",
    3: "arguments_complete",
    4: "notify_complete",
    5: "current_path_begin",
    6: "current_path_complete",
    7: "process_paths_begin",
    8: "process_paths_complete",
    9: "read_configuration_begin",
    10: "read_configuration_complete",
    11: "logging_begin",
    12: "logging_complete",
    13: "settings_begin",
    14: "settings_complete",
    15: "debug_recording_complete",
    16: "mouse_complete",
    17: "encoding_begin",
    18: "encoding_complete",
    19: "data_paths_begin",
    20: "data_paths_complete",
    21: "resource_complete",
    22: "archives_complete",
    23: "content_complete",
    24: "groundcover_complete",
    25: "startup_complete",
    26: "scripts_complete",
    27: "fallback_begin",
    28: "fallback_complete",
    29: "other_complete",
    30: "complete",
}


def analyze(trace_path: Path, exception_path: Path | None = None) -> dict[str, object]:
    raw = trace_path.read_bytes()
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
                "variant": int(match.group("variant")),
                "sequence": sequence,
                "stage": STAGES.get(sequence, "unknown"),
                "value": int(match.group("value")),
            }
        )

    sequences = [int(record["sequence"]) for record in records]
    variants = {int(record["variant"]) for record in records}
    exact_prefix = sequences == list(range(1, len(sequences) + 1))
    valid = (
        not malformed
        and bool(records)
        and exact_prefix
        and len(variants) == 1
        and variants.issubset({951, 952, 953, 954})
        and all(sequence in STAGES for sequence in sequences)
    )

    exception: dict[str, object] | None = None
    if exception_path is not None and exception_path.is_file():
        exception_raw = exception_path.read_bytes()
        header, separator, message = exception_raw.partition(b"\n")
        match = EXCEPTION_RE.fullmatch(header.decode("utf-8", errors="replace"))
        exception_valid = bool(
            separator
            and match is not None
            and int(match.group("schema")) == 1
            and len(message.rstrip(b"\n")) == int(match.group("bytes"))
        )
        exception = {
            "path": str(exception_path.resolve()),
            "bytes": len(exception_raw),
            "sha256": hashlib.sha256(exception_raw).hexdigest(),
            "valid": exception_valid,
            "variant": int(match.group("variant")) if match is not None else None,
            "message_bytes": int(match.group("bytes")) if match is not None else None,
            "message": message.rstrip(b"\n").decode("utf-8", errors="replace"),
        }

    last_sequence = sequences[-1] if sequences else None
    if not valid:
        classification = "invalid_trace"
    elif last_sequence == 30:
        classification = "parse_options_completed"
    else:
        classification = f"{STAGES[last_sequence]}_no_next_stage"

    return {
        "schema_version": 1,
        "work_package": "WP-950",
        "variant": next(iter(variants)) if len(variants) == 1 else None,
        "source": {
            "path": str(trace_path.resolve()),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "parser": {
            "valid": valid,
            "line_count": len(decoded.splitlines()),
            "record_count": len(records),
            "stages_are_exact_prefix": exact_prefix,
            "single_variant": len(variants) == 1,
            "malformed_lines": malformed,
        },
        "classification": classification,
        "exception": exception,
        "last_stage": records[-1] if records else None,
        "records": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--exception", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    if not args.trace.is_file():
        parser.error(f"trace is not a file: {args.trace}")
    result = analyze(args.trace, args.exception)
    if args.output is not None:
        args.output.write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    print(json.dumps(result, indent=2 if args.pretty else None, sort_keys=not args.pretty))
    return 0 if result["parser"]["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
