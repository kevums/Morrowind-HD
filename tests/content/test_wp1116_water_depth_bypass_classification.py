from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1116WaterDepthBypassClassificationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1116-base-morrowind-water-depth-bypass-rpcs3-0001/water-depth-bypass-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1116-water-depth-bypass-classification.json"
            ).read_text(encoding="utf-8")
        )
        cls.control_stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1116-owned-base-morrowind-water-depth-control-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )
        cls.bypass_stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1116-owned-base-morrowind-water-depth-bypass-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 10)
        self.assertEqual(self.verification["checks_total"], 10)
        self.assertEqual(self.verification, self.report)

    def test_pair_uses_one_executable_and_one_depth_change(self) -> None:
        self.assertEqual(
            self.control_stage["wp1116_eboot_sha256"],
            self.bypass_stage["wp1116_eboot_sha256"],
        )
        self.assertTrue(self.control_stage["water_depth_test_applied"])
        self.assertFalse(self.bypass_stage["water_depth_test_applied"])
        self.assertFalse(self.control_stage["water_depth_write_applied"])
        self.assertFalse(self.bypass_stage["water_depth_write_applied"])

    def test_water_transform_rasterizes_without_depth(self) -> None:
        self.assertTrue(
            self.verification["checks"]["water_transform_rasterizes_without_depth"]
        )
        self.assertEqual(self.verification["control"]["exact_magenta_pixels"], 0)
        self.assertGreater(
            self.verification["depth_bypass"]["exact_magenta_pixels"], 200_000
        )
        self.assertTrue(
            self.verification["water_geometry_transform_and_rasterization_valid"]
        )

    def test_pale_gap_is_above_water_projection(self) -> None:
        self.assertTrue(
            self.verification["checks"]["pale_gap_outside_water_projection"]
        )
        pale = self.verification["depth_bypass"]["largest_pale_component"]
        water = self.verification["depth_bypass"]["largest_magenta_component"]
        self.assertLess(pale["bottom"], water["top"])
        self.assertTrue(self.verification["pale_gap_outside_visible_water_projection"])

    def test_completion_and_hardware_claims_stay_open(self) -> None:
        self.assertFalse(
            self.verification["production_depth_occlusion_proven_incorrect"]
        )
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["single_player_session_complete"])
        self.assertFalse(self.verification["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
