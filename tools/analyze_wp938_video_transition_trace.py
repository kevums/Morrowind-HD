#!/usr/bin/env python3
"""Decode the durable WP-938 physical video-transition trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


TRACE_RE = re.compile(
    r"OPENMW_PS3_VIDEO_TRANSITION_STAGE schema=(?P<schema>\d+) "
    r"sequence=(?P<sequence>\d+) phase=(?P<phase>[a-z0-9_]+) "
    r"result=(?P<result>-?\d+) configured=0x(?P<configured>[0-9a-fA-F]{2}) "
    r"target=0x(?P<target>[0-9a-fA-F]{2}) pitch=(?P<pitch>\d+) "
    r"capacity_height=(?P<height>\d+) reused_adopted=(?P<reused>[01])"
)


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
                "phase": match.group("phase"),
                "result": int(match.group("result")),
                "configured_resolution": int(match.group("configured"), 16),
                "target_resolution": int(match.group("target"), 16),
                "pitch": int(match.group("pitch")),
                "capacity_height": int(match.group("height")),
                "reused_adopted": match.group("reused") == "1",
            }
        )

    contiguous = [record["sequence"] for record in records] == list(
        range(1, len(records) + 1)
    )
    starts_correctly = bool(records) and records[0]["phase"] == "begin" \
        and records[0]["result"] == 0
    advisories = [
        record for record in records
        if record["result"] != 0
        and str(record["phase"]).endswith("_advisory")
    ]
    failed = next(
        (
            record for record in records
            if record["result"] != 0
            and not str(record["phase"]).endswith("_advisory")
        ),
        None,
    )
    completed = bool(records) and records[-1]["phase"] in {
        "complete", "retained_adopted"
    } and records[-1]["result"] == 0
    parser_valid = not malformed and contiguous and starts_correctly
    if not parser_valid:
        classification = "invalid_trace"
    elif completed and failed is None:
        classification = (
            "video_transition_completed_with_advisory"
            if advisories else "video_transition_completed"
        )
    elif failed is not None:
        classification = "video_transition_failed"
    else:
        classification = "video_transition_stopped_inside_phase"
    return {
        "schema_version": 1,
        "work_package": "WP-938",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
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
        "failed_phase": failed["phase"] if failed is not None else None,
        "advisory_phases": [record["phase"] for record in advisories],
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
