#!/usr/bin/env python3
"""Decode the append-only WP-625 physical renderer-handoff trace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path


TRACE_RE = re.compile(
    r"^OPENMW_PS3_HANDOFF_STAGE schema=(?P<schema>\d+) "
    r"sequence=(?P<sequence>\d+) value=(?P<value>\d+)$"
)
STARTUP_TRACE_RE = re.compile(
    r"^OPENMW_PS3_STARTUP_STAGE schema=(?P<schema>\d+) "
    r"sequence=(?P<sequence>\d+)$"
)

STAGE_NAMES = {
    1: "legacy_sink_clear_begin",
    2: "legacy_sink_clear_complete",
    3: "boundary_reset_begin",
    4: "boundary_reset_complete",
    5: "boundary_stats_begin",
    6: "boundary_stats_complete",
    7: "native_runtime_begin",
    8: "native_runtime_complete",
    9: "context_adopt_begin",
    10: "context_adopt_complete",
    11: "filter_configure_begin",
    12: "filter_configure_complete",
    13: "device_initialize_begin",
    14: "device_initialize_complete",
    15: "sink_install_begin",
    16: "sink_install_complete",
    17: "native_marker_begin",
    18: "native_marker_complete",
    19: "frame_binding_begin",
    20: "frame_binding_complete",
    21: "frame_surface_begin",
    22: "frame_surface_complete",
    23: "frame_marker_begin",
    24: "frame_marker_complete",
    25: "entry_marker_begin",
    26: "entry_marker_complete",
    27: "state_resolved",
    28: "cleanup_begin",
    29: "sink_uninstall_complete",
    30: "device_shutdown_complete",
    31: "input_clear_complete",
    32: "begin_return",
}

RISKY_BEGIN_OPERATIONS = {
    1: "legacy_command_sink_clear",
    3: "legacy_gl_boundary_reset",
    5: "legacy_gl_boundary_stats_read",
    7: "native_rsx_runtime_construction",
    9: "transferred_rsx_context_adoption",
    11: "presentation_filter_configuration",
    13: "rsx_device_initialization",
    15: "native_command_sink_installation",
    17: "native_sink_marker_write",
    19: "native_frame_binding_read",
    21: "native_frame_surface_read",
    23: "frame_lifecycle_marker_write",
    25: "game_shell_entry_marker_write",
    28: "failed_handoff_command_sink_uninstall",
    29: "failed_handoff_rsx_device_shutdown",
    30: "failed_handoff_gameplay_input_clear",
    31: "post_cleanup_logging_or_begin_return_record",
}

RESULT_STAGES = {
    2: "legacy_command_sink_clear",
    4: "legacy_gl_boundary_reset",
    6: "legacy_gl_boundary_reset_validation",
    8: "native_rsx_runtime_construction",
    10: "transferred_rsx_context_adoption",
    12: "presentation_filter_configuration",
    14: "rsx_device_initialization",
    16: "native_command_sink_installation",
    18: "native_sink_marker_write",
    20: "native_frame_binding_read",
    22: "native_frame_surface_read",
    24: "frame_lifecycle_marker_write",
    26: "game_shell_entry_marker_write",
    27: "complete_handoff_state",
}


@dataclass(frozen=True)
class Record:
    line: int
    sequence: int
    value: int

    def as_json(self) -> dict[str, object]:
        return {
            "line": self.line,
            "sequence": self.sequence,
            "name": STAGE_NAMES[self.sequence],
            "value": self.value,
        }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_path(records: list[Record]) -> bool:
    sequences = [record.sequence for record in records]
    if not sequences or sequences[0] != 1:
        return False
    if sequences[-1] <= 31:
        return sequences == list(range(1, sequences[-1] + 1))
    return sequences in (list(range(1, 33)), [*range(1, 28), 32])


def first_failed_result(records: list[Record]) -> Record | None:
    return next(
        (
            record
            for record in records
            if record.sequence in RESULT_STAGES and record.value == 0
        ),
        None,
    )


def value_integrity_errors(records: list[Record]) -> list[str]:
    values = {record.sequence: record.value for record in records}
    errors = [
        f"sequence {record.sequence} has non-Boolean value {record.value}"
        for record in records
        if record.value not in (0, 1)
    ]

    fixed_values = {
        1: 0,
        2: 1,
        3: 0,
        4: 1,
        5: 0,
        7: 0,
        8: 1,
        28: 0,
        29: 1,
        30: 1,
        31: 1,
    }
    for sequence, expected in fixed_values.items():
        if sequence in values and values[sequence] != expected:
            errors.append(
                f"sequence {sequence} must have value {expected}, got {values[sequence]}"
            )

    equal_relations = {
        9: 6,
        11: 10,
        13: 12,
        15: 14,
        17: 16,
        19: 16,
        21: 16,
        32: 27,
    }
    for sequence, source in equal_relations.items():
        if sequence in values and source in values and values[sequence] != values[source]:
            errors.append(
                f"sequence {sequence} must equal sequence {source} "
                f"({values[source]}), got {values[sequence]}"
            )

    short_circuit_relations = {
        12: 11,
        14: 13,
        16: 15,
        18: 17,
        24: 23,
        26: 25,
    }
    for sequence, prerequisite in short_circuit_relations.items():
        if (
            sequence in values
            and prerequisite in values
            and values[prerequisite] == 0
            and values[sequence] != 0
        ):
            errors.append(
                f"sequence {sequence} cannot succeed after sequence {prerequisite} failed"
            )

    if 23 in values and (
        values.get(20) == 0 or values.get(22) == 0
    ) and values[23] != 0:
        errors.append("sequence 23 cannot be ready with an unready binding or surface")

    shell_inputs = (6, 14, 16, 18, 23, 24)
    if 25 in values and all(sequence in values for sequence in shell_inputs):
        expected = int(all(values[sequence] == 1 for sequence in shell_inputs))
        if values[25] != expected:
            errors.append(
                f"sequence 25 must resolve shell readiness to {expected}, got {values[25]}"
            )
    if 27 in values and 25 in values and 26 in values:
        expected = int(values[25] == 1 and values[26] == 1)
        if values[27] != expected:
            errors.append(
                f"sequence 27 must resolve final state to {expected}, got {values[27]}"
            )
    return errors


def stopped_classification(last: Record) -> tuple[str, str | None, str]:
    operation = RISKY_BEGIN_OPERATIONS.get(last.sequence)
    if operation is not None:
        if last.sequence == 13:
            action = (
                "instrument or fix RsxRenderDevice::initialize; the physical "
                "console failed after its begin record and before it returned"
            )
        elif last.sequence in (28, 29, 30, 31):
            action = (
                f"inspect {operation}; the failed-handoff cleanup did not reach "
                "its next durable checkpoint"
            )
        else:
            action = (
                f"inspect {operation}; its begin checkpoint is durable and its "
                "following checkpoint is absent"
            )
        return "hard_failure_in_operation", operation, action

    if last.sequence == 27 and last.value == 1:
        return (
            "hard_failure_after_success_state_before_begin_return",
            "post_handoff_logging_or_begin_return_record",
            "add an engine-entry checkpoint after GameShell::begin returns",
        )
    if last.sequence == 27:
        return (
            "hard_failure_before_failed_handoff_cleanup",
            "failed_handoff_cleanup_entry",
            "inspect the transition from state resolution into cleanup",
        )
    return (
        "trace_stopped_between_operations",
        None,
        "inspect the code between the last completion and the next begin checkpoint",
    )


def analyze_attempt(index: int, records: list[Record]) -> dict[str, object]:
    path_valid = expected_path(records)
    value_errors = value_integrity_errors(records)
    values_valid = not value_errors
    last = records[-1]
    failed = first_failed_result(records)
    classification: str
    failing_operation: str | None = None
    next_action: str
    handoff_succeeded = False
    begin_returned: bool | None = None

    if not path_valid or not values_valid:
        classification = "invalid_record_order_or_value"
        next_action = "preserve the trace and inspect it manually before drawing a crash boundary"
    elif last.sequence != 32:
        classification, failing_operation, next_action = stopped_classification(last)
    else:
        begin_returned = bool(last.value)
        state = next(record for record in records if record.sequence == 27)
        cleanup_present = any(record.sequence == 28 for record in records)
        if state.value == 1 and last.value == 1 and not cleanup_present and failed is None:
            classification = "handoff_completed_begin_returned_true"
            handoff_succeeded = True
            next_action = "instrument engine entry after GameShell::begin; the renderer handoff completed"
        elif state.value == 0 and last.value == 0 and cleanup_present and failed is not None:
            classification = "handoff_reported_failure_cleanup_completed"
            failing_operation = RESULT_STAGES[failed.sequence]
            next_action = (
                f"fix {failing_operation}; it is the first completed handoff stage "
                "that reported failure"
            )
        else:
            classification = "internally_inconsistent_completed_trace"
            next_action = "preserve the trace and inspect its state, cleanup, and return values manually"

    return {
        "index": index,
        "integrity_valid": path_valid and values_valid,
        "sequence_integrity_valid": path_valid,
        "value_integrity_valid": values_valid,
        "value_integrity_errors": value_errors,
        "classification": classification,
        "record_count": len(records),
        "sequences": [record.sequence for record in records],
        "last_stage": last.as_json(),
        "first_failed_result": failed.as_json() if failed is not None else None,
        "failing_operation": failing_operation,
        "handoff_succeeded": handoff_succeeded,
        "begin_returned": begin_returned,
        "next_action": next_action,
        "records": [record.as_json() for record in records],
    }


def analyze(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    records: list[Record] = []
    companion_startup_records: list[dict[str, int]] = []
    malformed_lines: list[dict[str, object]] = []
    blank_lines = 0
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            blank_lines += 1
            continue
        match = TRACE_RE.fullmatch(line)
        if match is None:
            startup_match = STARTUP_TRACE_RE.fullmatch(line)
            if startup_match is not None:
                startup_schema = int(startup_match.group("schema"))
                startup_sequence = int(startup_match.group("sequence"))
                if startup_schema == 1 and 1 <= startup_sequence <= 6:
                    companion_startup_records.append(
                        {"line": line_number, "sequence": startup_sequence}
                    )
                    continue
            malformed_lines.append({"line": line_number, "text": raw_line})
            continue
        schema = int(match.group("schema"))
        sequence = int(match.group("sequence"))
        value = int(match.group("value"))
        if schema != 1 or sequence not in STAGE_NAMES:
            malformed_lines.append({"line": line_number, "text": raw_line})
            continue
        records.append(Record(line_number, sequence, value))

    attempts: list[list[Record]] = []
    orphan_records: list[Record] = []
    for record in records:
        if record.sequence == 1:
            attempts.append([])
        if not attempts:
            orphan_records.append(record)
        else:
            attempts[-1].append(record)

    analyzed_attempts = [
        analyze_attempt(index, attempt)
        for index, attempt in enumerate(attempts, start=1)
        if attempt
    ]
    selected = analyzed_attempts[-1] if analyzed_attempts else None
    parser_valid = (
        not malformed_lines
        and not orphan_records
        and selected is not None
        and all(attempt["integrity_valid"] for attempt in analyzed_attempts)
    )
    return {
        "schema_version": 1,
        "work_package": "WP-625",
        "source": {
            "path": str(path.resolve()),
            "bytes": len(raw),
            "sha256": sha256_file(path),
        },
        "parser": {
            "valid": parser_valid,
            "line_count": len(text.splitlines()),
            "record_count": len(records),
            "blank_line_count": blank_lines,
            "companion_startup_record_count": len(companion_startup_records),
            "companion_startup_records": companion_startup_records,
            "malformed_lines": malformed_lines,
            "orphan_records": [record.as_json() for record in orphan_records],
        },
        "attempt_count": len(analyzed_attempts),
        "attempts": analyzed_attempts,
        "selected_attempt": selected["index"] if selected is not None else None,
        "classification": selected["classification"] if selected is not None else "no_launch_attempt",
        "failing_operation": selected["failing_operation"] if selected is not None else None,
        "next_action": selected["next_action"] if selected is not None else "supply a trace containing sequence 1",
    }


def write_json(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--output", type=Path, help="also write the complete JSON result")
    parser.add_argument("--pretty", action="store_true", help="pretty-print JSON to stdout")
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
