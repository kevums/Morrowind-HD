from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = ROOT / "tools" / "analyze_wp665_combined_load.py"
SPEC = importlib.util.spec_from_file_location("analyze_wp665_combined_load", TOOL_PATH)
assert SPEC is not None and SPEC.loader is not None
TOOL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TOOL)


def record(
    sequence: int, measured: int, schema: int = 1, **changes: int | str
) -> str:
    values: dict[str, int | str] = {
        "schema": schema,
        "sequence": sequence,
        "phase": "periodic",
        "required": 1,
        "profile": 2,
        "frame_packed": 1,
        "target_pairs": 30,
        "input_samples": measured + 1,
        "frames": measured + sequence,
        "complete": measured,
        "measured": measured,
        "floor_pass": measured,
        "floor_miss": 0,
        "incomplete": sequence,
        "fresh_miss": 0,
        "input_unready": 0,
        "hands_incomplete": 0,
        "input_budget_miss": 0,
        "cadence_missed": 0,
        "max_input_us": 4_000,
        "max_pair_us": 33_334,
        "max_frame_us": 25_000,
        "tier": 0,
        "tier_changes": 0,
        "shadow_budget": 3,
        "terrain_budget_percent": 100,
        "filter_allowed": 1,
        "preserve_move": 1,
        "preserve_hands": 1,
        "preserve_eyes": 1,
        "preserve_ui": 1,
    }
    if schema == 2:
        values["stereo_mode"] = 1
    values.update(changes)
    return "OPENMW_PS3_COMBINED_LOAD " + " ".join(
        f"{key}={value}" for key, value in values.items()
    ) + "\n"


class AnalyzeWp665CombinedLoadTest(unittest.TestCase):
    def analyze_text(self, text: str) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "trace.txt"
            path.write_text(text, encoding="utf-8", newline="\n")
            return TOOL.analyze(path)

    def test_short_clean_run_meets_floor_without_claiming_acceptance(self) -> None:
        result = self.analyze_text(record(1, 120))
        self.assertTrue(result["parser"]["valid"])
        self.assertTrue(result["floor_contract_met"])
        self.assertFalse(result["long_run_accepted"])
        self.assertEqual(result["classification"], "maximum_load_short_run_floor_met")

    def test_long_clean_run_is_accepted(self) -> None:
        result = self.analyze_text(record(1, 18_000, phase="shutdown"))
        self.assertTrue(result["long_run_accepted"])
        self.assertEqual(
            result["classification"],
            "maximum_load_long_run_floor_accepted",
        )

    def test_v2_accepts_each_explicit_stereo_mode(self) -> None:
        for stereo_mode, frame_packed in ((1, 1), (2, 0), (3, 0)):
            result = self.analyze_text(
                record(
                    1,
                    18_000,
                    schema=2,
                    phase="shutdown",
                    stereo_mode=stereo_mode,
                    frame_packed=frame_packed,
                )
            )
            self.assertTrue(result["long_run_accepted"], stereo_mode)

    def test_floor_miss_and_quality_transition_fail_contract(self) -> None:
        result = self.analyze_text(
            record(
                1,
                120,
                floor_pass=119,
                floor_miss=1,
                max_pair_us=40_000,
                tier=1,
                tier_changes=1,
                shadow_budget=2,
                terrain_budget_percent=75,
                filter_allowed=0,
            )
        )
        self.assertTrue(result["parser"]["valid"])
        self.assertFalse(result["floor_contract_met"])
        self.assertEqual(
            result["classification"],
            "maximum_load_floor_or_preservation_missed",
        )

    def test_nonmaximum_configuration_is_not_accepted(self) -> None:
        result = self.analyze_text(
            record(1, 120, required=0, profile=0, frame_packed=0, target_pairs=60)
        )
        self.assertEqual(result["classification"], "not_dual_move_stereo_30")

    def test_regressed_counter_and_malformed_line_are_invalid(self) -> None:
        result = self.analyze_text(
            record(1, 120) + record(2, 119) + "damaged line\n"
        )
        self.assertFalse(result["parser"]["valid"])
        self.assertTrue(result["parser"]["malformed_lines"])
        self.assertTrue(result["parser"]["integrity_errors"])


if __name__ == "__main__":
    unittest.main()
