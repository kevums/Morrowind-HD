#!/usr/bin/env python3
"""Validate a dual-Move/720p-stereo maximum-load performance trace."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


PREFIX = "OPENMW_PS3_COMBINED_LOAD"
MINIMUM_ACCEPTANCE_MEASUREMENTS = 18_000
PAIR_BUDGET_USECS = 33_334
INPUT_BUDGET_USECS = 8_000
TEXT_FIELDS = {"phase"}
REQUIRED_FIELDS_V1 = {
    "schema",
    "sequence",
    "phase",
    "required",
    "profile",
    "frame_packed",
    "target_pairs",
    "input_samples",
    "frames",
    "complete",
    "measured",
    "floor_pass",
    "floor_miss",
    "incomplete",
    "fresh_miss",
    "input_unready",
    "hands_incomplete",
    "input_budget_miss",
    "cadence_missed",
    "max_input_us",
    "max_pair_us",
    "max_frame_us",
    "tier",
    "tier_changes",
    "shadow_budget",
    "terrain_budget_percent",
    "filter_allowed",
    "preserve_move",
    "preserve_hands",
    "preserve_eyes",
    "preserve_ui",
}
REQUIRED_FIELDS_V2 = REQUIRED_FIELDS_V1 | {"stereo_mode"}
COUNTERS = {
    "input_samples",
    "frames",
    "complete",
    "measured",
    "floor_pass",
    "floor_miss",
    "incomplete",
    "fresh_miss",
    "input_unready",
    "hands_incomplete",
    "input_budget_miss",
    "cadence_missed",
    "tier_changes",
}
MAXIMA = {"max_input_us", "max_pair_us", "max_frame_us"}
BOOLEAN_FIELDS = {
    "required",
    "frame_packed",
    "filter_allowed",
    "preserve_move",
    "preserve_hands",
    "preserve_eyes",
    "preserve_ui",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_record(line_number: int, line: str) -> tuple[dict[str, object] | None, str | None]:
    parts = line.split()
    if not parts or parts[0] != PREFIX:
        return None, "unexpected record prefix"
    values: dict[str, object] = {"line": line_number}
    for token in parts[1:]:
        if "=" not in token:
            return None, f"field has no equals sign: {token}"
        key, value = token.split("=", 1)
        if not key or not value or key in values:
            return None, f"invalid or duplicate field: {token}"
        if key in TEXT_FIELDS:
            values[key] = value
            continue
        try:
            parsed = int(value, 10)
        except ValueError:
            return None, f"field is not a base-10 integer: {token}"
        if parsed < 0:
            return None, f"field is negative: {token}"
        values[key] = parsed
    schema = values.get("schema")
    required_fields = REQUIRED_FIELDS_V1 if schema == 1 else REQUIRED_FIELDS_V2
    actual = set(values) - {"line"}
    if schema not in (1, 2) or actual != required_fields:
        missing = sorted(required_fields - actual)
        extra = sorted(actual - required_fields)
        return None, f"field contract mismatch: missing={missing} extra={extra}"
    if schema == 1:
        values["stereo_mode"] = 1 if values["frame_packed"] == 1 else 0
    for field in BOOLEAN_FIELDS:
        if values[field] not in (0, 1):
            return None, f"non-Boolean {field}: {values[field]}"
    return values, None


def analyze(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    records: list[dict[str, object]] = []
    malformed: list[dict[str, object]] = []
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        record, error = parse_record(line_number, line)
        if record is None:
            malformed.append({"line": line_number, "text": raw_line, "error": error})
        else:
            records.append(record)

    integrity_errors: list[str] = []
    for index, record in enumerate(records, start=1):
        if record["sequence"] != index:
            integrity_errors.append(
                f"record {index} has sequence {record['sequence']}"
            )
        if record["floor_pass"] + record["floor_miss"] != record["measured"]:
            integrity_errors.append(
                f"sequence {record['sequence']} has inconsistent floor accounting"
            )
        if record["measured"] > record["complete"]:
            integrity_errors.append(
                f"sequence {record['sequence']} measures more required frames than complete frames"
            )
        if record["complete"] > record["frames"]:
            integrity_errors.append(
                f"sequence {record['sequence']} has more complete measurements than frames"
            )
        if index > 1:
            previous = records[index - 2]
            for field in COUNTERS | MAXIMA:
                if record[field] < previous[field]:
                    integrity_errors.append(
                        f"sequence {record['sequence']} regressed {field}"
                    )

    selected = records[-1] if records else None
    parser_valid = bool(records) and not malformed and not integrity_errors
    classification = "invalid_trace"
    next_action = "preserve the trace and inspect malformed or inconsistent records"
    floor_contract_met = False
    long_run_accepted = False
    if parser_valid and selected is not None:
        maximum_configuration = (
            selected["required"] == 1
            and selected["profile"] == 2
            and selected["stereo_mode"] in (1, 2, 3)
            and selected["frame_packed"]
                == (1 if selected["stereo_mode"] == 1 else 0)
            and selected["target_pairs"] == 30
        )
        preservation_contract = all(
            selected[field] == 1
            for field in (
                "preserve_move",
                "preserve_hands",
                "preserve_eyes",
                "preserve_ui",
            )
        )
        floor_contract_met = (
            maximum_configuration
            and selected["measured"] > 0
            and selected["floor_pass"] == selected["measured"]
            and selected["floor_miss"] == 0
            and selected["fresh_miss"] == 0
            and selected["input_unready"] == 0
            and selected["hands_incomplete"] == 0
            and selected["input_budget_miss"] == 0
            and selected["cadence_missed"] == 0
            and selected["max_input_us"] <= INPUT_BUDGET_USECS
            and selected["max_pair_us"] <= PAIR_BUDGET_USECS
            and selected["max_frame_us"] <= PAIR_BUDGET_USECS
            and selected["tier"] == 0
            and selected["tier_changes"] == 0
            and selected["shadow_budget"] == 3
            and selected["terrain_budget_percent"] == 100
            and selected["filter_allowed"] == 1
            and preservation_contract
        )
        long_run_accepted = (
            floor_contract_met
            and selected["measured"] >= MINIMUM_ACCEPTANCE_MEASUREMENTS
        )
        if not maximum_configuration:
            classification = "not_dual_move_stereo_30"
            next_action = "repeat with Dual Move and a 720p stereo mode selected"
        elif selected["measured"] == 0:
            classification = "maximum_load_not_measured"
            next_action = "run until at least one complete measured stereo pair is recorded"
        elif long_run_accepted:
            classification = "maximum_load_long_run_floor_accepted"
            next_action = "retain the trace as physical maximum-load performance evidence"
        elif floor_contract_met:
            classification = "maximum_load_short_run_floor_met"
            next_action = (
                f"continue to {MINIMUM_ACCEPTANCE_MEASUREMENTS} measured pairs "
                "without a miss or quality transition"
            )
        else:
            classification = "maximum_load_floor_or_preservation_missed"
            next_action = "inspect the failing counters and quality tier before claiming 30 pairs/s"

    return {
        "schema_version": 1,
        "work_package": "WP-665",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": sha256_file(path),
        },
        "parser": {
            "valid": parser_valid,
            "line_count": len(text.splitlines()),
            "record_count": len(records),
            "malformed_lines": malformed,
            "integrity_errors": integrity_errors,
        },
        "acceptance_contract": {
            "minimum_measurements": MINIMUM_ACCEPTANCE_MEASUREMENTS,
            "pair_budget_usecs": PAIR_BUDGET_USECS,
            "input_budget_usecs": INPUT_BUDGET_USECS,
            "zero_floor_misses": True,
            "zero_cadence_misses": True,
            "zero_quality_transitions": True,
            "preserve_move_hands_eyes_and_ui": True,
            "accepted_stereo_modes": [
                "frame_packed",
                "frame_sequential",
                "side_by_side",
            ],
        },
        "selected_record": selected,
        "floor_contract_met": floor_contract_met,
        "long_run_accepted": long_run_accepted,
        "classification": classification,
        "next_action": next_action,
        "records": records,
    }


def write_json(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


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
        write_json(args.output, result)
    print(json.dumps(result, indent=2 if args.pretty else None, sort_keys=not args.pretty))
    return 0 if result["parser"]["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
