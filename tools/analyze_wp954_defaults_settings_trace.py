#!/usr/bin/env python3
"""Decode the durable WP954 direct-default-settings trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


TRACE_RE = re.compile(
    r"^OPENMW_PS3_DEFAULTS_SETTINGS schema=(?P<schema>\d+) "
    r"variant=(?P<variant>\d+) sequence=(?P<sequence>\d+) "
    r"value=(?P<value>\d+)$"
)
STAGES = {
    1: "begin",
    2: "path_ready",
    3: "metadata_exists",
    4: "native_open_complete",
    5: "native_bytes",
    6: "parser_begin",
    7: "parser_complete",
    8: "static_defaults_complete",
    9: "user_settings_complete",
    10: "static_values_complete",
    11: "complete",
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
        and variants == {954}
        and all(sequence in STAGES for sequence in sequences)
    )
    values = {int(record["sequence"]): int(record["value"]) for record in records}
    complete = valid and sequences[-1] == 11
    direct_default_read_passed = bool(
        complete
        and values.get(4) == 1
        and values.get(5) == 61004
        and values.get(7, 0) > 0
        and values.get(8) == 1
        and values.get(10) == 1
        and values.get(11, 0) > 0
    )

    if not valid:
        classification = "invalid_trace"
    elif complete and direct_default_read_passed:
        classification = "direct_default_settings_completed"
    elif complete:
        classification = "defaults_trace_completed_with_failed_contract"
    else:
        classification = f"{STAGES[sequences[-1]]}_no_next_stage"

    return {
        "schema_version": 1,
        "work_package": "WP-954",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
        "parser": {
            "valid": valid,
            "line_count": len(decoded.splitlines()),
            "record_count": len(records),
            "stages_are_exact_prefix": exact_prefix,
            "single_expected_variant": variants == {954},
            "malformed_lines": malformed,
        },
        "classification": classification,
        "metadata_exists": values.get(3),
        "native_open_complete": values.get(4),
        "native_bytes": values.get(5),
        "parsed_default_settings": values.get(7),
        "initialized_settings": values.get(11),
        "direct_default_read_passed": direct_default_read_passed,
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
    return 0 if result["direct_default_read_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
