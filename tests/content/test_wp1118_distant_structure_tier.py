from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1118DistantStructureTierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1118-base-morrowind-distant-structure-tier-v4-rpcs3-0002/distant-structure-tier-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1118-distant-structure-tier.json").read_text(
                encoding="utf-8"
            )
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 11)
        self.assertEqual(self.verification["checks_total"], 11)
        self.assertEqual(self.verification, self.report)

    def test_structure_tier_is_selective(self) -> None:
        self.assertGreaterEqual(self.verification["distant_activation_count"], 50)
        self.assertEqual(self.verification["forbidden_distant_activation_count"], 0)
        self.assertEqual(self.verification["non_structure_distant_activation_count"], 0)
        self.assertIn("ex_nord_house_01", self.verification["distant_structure_ids"])
        self.assertNotIn("ex_nord_rock_01", self.verification["distant_structure_ids"])

    def test_gap_is_replaced_with_structure(self) -> None:
        self.assertGreater(self.verification["control"]["pale_pixels"], 5_000)
        self.assertEqual(self.verification["refined"]["pale_pixels"], 0)
        self.assertGreater(
            self.verification["gap_region"]["refined"]["neutral_structure_pixels"],
            7_000,
        )

    def test_memory_and_performance_remain_bounded(self) -> None:
        self.assertGreaterEqual(
            self.verification["minimum_distant_available_before_bytes"],
            12 * 1024 * 1024,
        )
        self.assertGreaterEqual(
            self.verification["refined"]["simulation_fps_average"], 30.0
        )
        self.assertGreater(self.verification["simulation_fps_delta"], -8.0)

    def test_completion_and_hardware_claims_stay_open(self) -> None:
        self.assertFalse(self.verification["production_policy_promoted"])
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(
            self.verification["single_player_start_to_visible_world_gate_complete"]
        )
        self.assertFalse(
            self.verification["tes3mp_start_to_visible_world_gate_complete"]
        )
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.verification["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
