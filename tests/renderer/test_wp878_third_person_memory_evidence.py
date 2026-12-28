import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/dependencies/wp878-third-person-memory-boundary.json"


class Wp878ThirdPersonMemoryEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_all_runtime_candidates_preserve_the_base_world_gate_but_fail_third_person(self) -> None:
        runtime_candidates = [
            candidate
            for candidate in self.report["candidate_runs"]
            if "base_native_world_gate_passed" in candidate
        ]
        self.assertEqual(len(runtime_candidates), 4)
        for candidate in runtime_candidates:
            self.assertTrue(candidate["base_native_world_gate_passed"])
            self.assertFalse(candidate["third_person_gate_passed"])

    def test_failure_is_scoped_to_the_outer_animation_rebuild(self) -> None:
        findings = self.report["findings"]
        self.assertTrue(findings["third_person_mode_is_set"])
        self.assertTrue(findings["inner_no_op_third_person_view_change_completes"])
        self.assertFalse(findings["outer_player_animation_rebuild_completes"])
        self.assertIn("updateNpcBase", findings["next_instrumentation_target"])

    def test_report_does_not_overclaim_candidate_or_hardware_status(self) -> None:
        remaining = self.report["remaining_boundary"]
        self.assertIn("not certified", remaining["third_person"])
        self.assertIn("failed engineering candidates", remaining["first_person"])
        self.assertIn("rejected", remaining["audio"])
        self.assertFalse(self.report["scope"]["hardware_test_requested"])

    def test_latest_package_and_stage_are_exactly_pinned(self) -> None:
        latest = self.report["candidate_runs"][-1]
        self.assertEqual(
            latest["eboot_sha256"],
            "e6b4adcf0c755503311d631cdd256fe65f3f9ecdaf39e847a09fb5df2aa2e133",
        )
        self.assertEqual(
            latest["package_sha256"],
            "c8153e44be16c18f1812fe45f99c6e3aa57b1ec022feb95dce236f2f70fa5060",
        )
        self.assertFalse(self.report["current_diagnostic_stage"]["distributable"])


if __name__ == "__main__":
    unittest.main()
