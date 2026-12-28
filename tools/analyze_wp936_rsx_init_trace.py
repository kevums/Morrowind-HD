#!/usr/bin/env python3
"""Decode the durable WP-936 physical RSX initialization trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


TRACE_RE = re.compile(
    r"OPENMW_PS3_RSX_INIT_STAGE schema=(?P<schema>\d+) "
    r"sequence=(?P<sequence>\d+) stage=(?P<stage>[a-z0-9_]+) "
    r"phase=(?P<phase>begin|complete) value=(?P<value>[01]) "
    r"display_profile=(?P<profile>\d+) stereo_mode=(?P<stereo>\d+)"
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    records: list[dict[str, object]] = []
    malformed: list[dict[str, object]] = []
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        match = TRACE_RE.fullmatch(raw_line.strip())
        if match is None:
            malformed.append({"line": line_number, "text": raw_line})
            continue
        records.append(
            {
                "line": line_number,
                "sequence": int(match.group("sequence")),
                "stage": match.group("stage"),
                "phase": match.group("phase"),
                "value": int(match.group("value")),
                "display_profile": int(match.group("profile")),
                "stereo_mode": int(match.group("stereo")),
            }
        )

    contiguous = [record["sequence"] for record in records] == list(
        range(1, len(records) + 1)
    )
    starts_correctly = bool(records) and records[0]["stage"] == "initialize" \
        and records[0]["phase"] == "begin" and records[0]["value"] == 0
    failed = next(
        (
            record
            for record in records
            if record["phase"] == "complete" and record["value"] == 0
        ),
        None,
    )
    completed = bool(records) and records[-1]["stage"] == "initialize" \
        and records[-1]["phase"] == "complete" and records[-1]["value"] == 1
    parser_valid = not malformed and contiguous and starts_correctly
    if not parser_valid:
        classification = "invalid_trace"
    elif completed and failed is None:
        classification = "rsx_initialization_completed"
    elif failed is not None:
        classification = "rsx_initialization_stage_failed"
    else:
        classification = "rsx_initialization_stopped_inside_stage"
    return {
        "schema_version": 1,
        "work_package": "WP-936",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": sha256_file(path),
        },
        "parser": {
            "valid": parser_valid,
            "line_count": len(text.splitlines()),
            "record_count": len(records),
            "sequences_contiguous": contiguous,
            "starts_correctly": starts_correctly,
            "malformed_lines": malformed,
        },
        "classification": classification,
        "failed_stage": failed["stage"] if failed is not None else None,
        "last_record": records[-1] if records else None,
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
