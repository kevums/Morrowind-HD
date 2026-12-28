from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1115WaterCoverageClassificationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1115-base-morrowind-water-coverage-probe-rpcs3-0001/water-coverage-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1115-water-coverage-classification.json"
            ).read_text(encoding="utf-8")
        )
        cls.control_stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1115-owned-base-morrowind-water-coverage-control-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.probe_stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1115-owned-base-morrowind-water-coverage-probe-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 10)
        self.assertEqual(self.verification["checks_total"], 10)
        self.assertEqual(self.verification, self.report)

    def test_pair_uses_one_executable(self) -> None:
        self.assertEqual(
            self.control_stage["wp1115_eboot_sha256"],
            self.probe_stage["wp1115_eboot_sha256"],
        )
        self.assertEqual(self.control_stage["water_coverage_mode"], "control")
        self.assertEqual(self.probe_stage["water_coverage_mode"], "probe")
        self.assertFalse(self.control_stage["water_coverage_probe_enabled"])
        self.assertTrue(self.probe_stage["water_coverage_probe_enabled"])

    def test_water_probe_does_not_cover_pale_gap(self) -> None:
        self.assertTrue(self.verification["checks"]["exact_marker_pair"])
        self.assertTrue(self.verification["checks"]["no_visible_magenta_water"])
        self.assertTrue(self.verification["checks"]["pale_gap_persists"])
        self.assertEqual(self.verification["control"]["exact_magenta_pixels"], 0)
        self.assertEqual(self.verification["probe"]["exact_magenta_pixels"], 0)
        self.assertGreater(self.verification["control"]["pale_pixels"], 5000)
        self.assertGreater(self.verification["probe"]["pale_pixels"], 5000)
        self.assertTrue(self.verification["water_candidate_rejected_for_pale_gap"])

    def test_inherited_environment_and_health_are_preserved(self) -> None:
        self.assertTrue(self.verification["checks"]["inherited_world_routes"])
        self.assertTrue(self.verification["checks"]["healthy_pair"])
        self.assertEqual(self.verification["control"]["maximum_exterior_residents"], 128)
        self.assertEqual(self.verification["probe"]["maximum_exterior_residents"], 128)

    def test_completion_and_hardware_claims_stay_open(self) -> None:
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["single_player_session_complete"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertTrue(self.verification["checks"]["claims_remain_open"])


if __name__ == "__main__":
    unittest.main()
