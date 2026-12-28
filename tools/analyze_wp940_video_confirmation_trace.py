#!/usr/bin/env python3
"""Decode the durable WP-940 nonfatal video-confirmation trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


TRACE_RE = re.compile(
    r"OPENMW_PS3_VIDEO_CONFIRMATION schema=(?P<schema>\d+) "
    r"resolution_result=(?P<resolution_result>-?\d+) "
    r"observed_size=(?P<observed_width>\d+)x(?P<observed_height>\d+) "
    r"expected_size=(?P<expected_width>\d+)x(?P<expected_height>\d+) "
    r"state_result=(?P<state_result>-?\d+) "
    r"observed_resolution=0x(?P<observed_resolution>[0-9a-fA-F]{2}) "
    r"expected_resolution=0x(?P<expected_resolution>[0-9a-fA-F]{2}) "
    r"resolution_match=(?P<resolution_match>[01]) "
    r"state_match=(?P<state_match>[01]) accepted=(?P<accepted>[01])"
)


def analyze(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    match = TRACE_RE.fullmatch(lines[0].strip()) if len(lines) == 1 else None
    record: dict[str, object] | None = None
    if match is not None:
        record = {
            "resolution_result": int(match.group("resolution_result")),
            "observed_width": int(match.group("observed_width")),
            "observed_height": int(match.group("observed_height")),
            "expected_width": int(match.group("expected_width")),
            "expected_height": int(match.group("expected_height")),
            "state_result": int(match.group("state_result")),
            "observed_resolution": int(match.group("observed_resolution"), 16),
            "expected_resolution": int(match.group("expected_resolution"), 16),
            "resolution_matches": match.group("resolution_match") == "1",
            "state_matches": match.group("state_match") == "1",
            "accepted": match.group("accepted") == "1",
        }
    valid = record is not None
    if not valid:
        classification = "invalid_trace"
    elif record["accepted"] and record["resolution_matches"] \
            and record["state_matches"]:
        classification = "confirmation_matched_and_accepted"
    elif record["accepted"]:
        classification = "confirmation_advisory_accepted"
    else:
        classification = "confirmation_rejected"
    return {
        "schema_version": 1,
        "work_package": "WP-940",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "parser": {
            "valid": valid,
            "line_count": len(lines),
            "malformed_lines": [] if valid else lines,
        },
        "classification": classification,
        "record": record,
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
