from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1120DistantGroundCoverTierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1120-base-morrowind-ground-cover-tier-v2-rpcs3-0001/distant-ground-cover-tier-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1120-distant-ground-cover-tier.json").read_text(encoding="utf-8")
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 12)
        self.assertEqual(self.verification["checks_total"], 12)
        self.assertEqual(self.verification, self.report)

    def test_ground_cover_tier_is_selective(self) -> None:
        self.assertGreaterEqual(self.verification["ground_cover_activation_count"], 30)
        self.assertGreaterEqual(self.verification["large_nordic_rock_activation_count"], 1)
        self.assertEqual(self.verification["control_forbidden_distant_activation_count"], 0)
        self.assertEqual(self.verification["refined_forbidden_distant_activation_count"], 0)
        self.assertIn("flora_bc_grass_01", self.verification["ground_cover_ids"])
        self.assertIn("ex_nord_rock_01", self.verification["ground_cover_ids"])

    def test_safe_binary_shape_is_preserved(self) -> None:
        self.assertEqual(self.verification["ps3_opd_size_hex"], "0x280578")
        self.assertEqual(self.verification["unsafe_extra_function_descriptors"], 0)

    def test_memory_and_performance_remain_bounded(self) -> None:
        self.assertGreaterEqual(self.verification["control"]["minimum_available_bytes"], 12 * 1024 * 1024)
        self.assertGreaterEqual(self.verification["refined"]["minimum_available_bytes"], 8 * 1024 * 1024)
        self.assertGreaterEqual(self.verification["refined"]["simulation_fps_average"], 30.0)
        self.assertGreater(self.verification["simulation_fps_delta"], -8.0)

    def test_visual_completion_and_hardware_claims_stay_open(self) -> None:
        self.assertTrue(self.verification["ground_cover_residency_validated_in_rpcs3"])
        self.assertFalse(self.verification["ground_cover_visible_improvement_attributed_in_rpcs3"])
        self.assertFalse(self.verification["production_policy_promoted"])
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(self.verification["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.verification["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
