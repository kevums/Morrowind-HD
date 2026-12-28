from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools" / "analyze_wp625_handoff_trace.py"
EVIDENCE = ROOT / "reports" / "dependencies" / "wp625-physical-handoff-trace.json"
SPEC = importlib.util.spec_from_file_location("analyze_wp625_handoff_trace", TOOL)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def line(sequence: int, value: int) -> str:
    return f"OPENMW_PS3_HANDOFF_STAGE schema=1 sequence={sequence} value={value}\n"


def attempt(last: int, zero_from: int | None = None) -> str:
    values = []
    for sequence in range(1, last + 1):
        value = 0 if sequence in (1, 3, 5, 7, 28) else 1
        if zero_from is not None and sequence >= zero_from:
            value = 0 if sequence not in (29, 30, 31) else 1
        values.append(line(sequence, value))
    return "".join(values)


class AnalyzeWp625HandoffTraceTest(unittest.TestCase):
    def analyze_text(self, value: str) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.txt"
            path.write_text(value, encoding="utf-8", newline="\n")
            return MODULE.analyze(path)

    def test_stage_map_matches_certificate(self) -> None:
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        self.assertEqual(
            MODULE.STAGE_NAMES,
            {
                stage["sequence"]: stage["name"]
                for stage in evidence["trace"]["stages"]
            },
        )

    def test_hard_crash_inside_device_initialize(self) -> None:
        result = self.analyze_text(attempt(13))
        self.assertTrue(result["parser"]["valid"])
        self.assertEqual(result["classification"], "hard_failure_in_operation")
        self.assertEqual(result["failing_operation"], "rsx_device_initialization")
        self.assertEqual(result["attempts"][0]["last_stage"]["sequence"], 13)

    def test_initialize_false_and_cleanup_completed(self) -> None:
        value = attempt(32, zero_from=14)
        result = self.analyze_text(value)
        selected = result["attempts"][0]
        self.assertEqual(
            selected["classification"],
            "handoff_reported_failure_cleanup_completed",
        )
        self.assertEqual(selected["failing_operation"], "rsx_device_initialization")
        self.assertFalse(selected["begin_returned"])
        self.assertEqual(selected["first_failed_result"]["sequence"], 14)

    def test_success_path_skips_cleanup(self) -> None:
        value = attempt(27) + line(32, 1)
        result = self.analyze_text(value)
        selected = result["attempts"][0]
        self.assertEqual(
            selected["classification"],
            "handoff_completed_begin_returned_true",
        )
        self.assertTrue(selected["handoff_succeeded"])
        self.assertTrue(selected["begin_returned"])

    def test_cleanup_crash_is_localized(self) -> None:
        value = attempt(29, zero_from=14)
        result = self.analyze_text(value)
        selected = result["attempts"][0]
        self.assertEqual(selected["classification"], "hard_failure_in_operation")
        self.assertEqual(
            selected["failing_operation"],
            "failed_handoff_rsx_device_shutdown",
        )

    def test_latest_of_multiple_attempts_is_selected(self) -> None:
        value = attempt(13) + attempt(27) + line(32, 1)
        result = self.analyze_text(value)
        self.assertEqual(result["attempt_count"], 2)
        self.assertEqual(result["selected_attempt"], 2)
        self.assertEqual(
            result["classification"],
            "handoff_completed_begin_returned_true",
        )

    def test_mirrored_wp530_channel_accepts_companion_startup_records(self) -> None:
        startup = "".join(
            f"OPENMW_PS3_STARTUP_STAGE schema=1 sequence={sequence}\n"
            for sequence in range(1, 7)
        )
        result = self.analyze_text(startup + attempt(13))
        self.assertTrue(result["parser"]["valid"])
        self.assertEqual(result["parser"]["companion_startup_record_count"], 6)
        self.assertEqual(result["classification"], "hard_failure_in_operation")
        self.assertEqual(result["failing_operation"], "rsx_device_initialization")

    def test_malformed_trace_is_not_valid(self) -> None:
        result = self.analyze_text(line(1, 0) + "damaged line\n")
        self.assertFalse(result["parser"]["valid"])
        self.assertEqual(len(result["parser"]["malformed_lines"]), 1)

    def test_out_of_order_trace_is_not_valid(self) -> None:
        result = self.analyze_text(line(1, 0) + line(3, 0))
        self.assertFalse(result["parser"]["valid"])
        self.assertFalse(result["attempts"][0]["integrity_valid"])

    def test_impossible_checkpoint_value_is_not_valid(self) -> None:
        result = self.analyze_text(line(1, 1))
        selected = result["attempts"][0]
        self.assertFalse(result["parser"]["valid"])
        self.assertFalse(selected["value_integrity_valid"])
        self.assertIn("sequence 1 must have value 0", selected["value_integrity_errors"][0])


if __name__ == "__main__":
    unittest.main()
