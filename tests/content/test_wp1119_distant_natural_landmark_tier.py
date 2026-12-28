from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1119DistantNaturalLandmarkTierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1119-base-morrowind-natural-landmark-tier-v2-rpcs3-0001/distant-natural-landmark-tier-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1119-distant-natural-landmark-tier.json").read_text(
                encoding="utf-8"
            )
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 12)
        self.assertEqual(self.verification["checks_total"], 12)
        self.assertEqual(self.verification, self.report)

    def test_natural_landmark_tier_is_selective(self) -> None:
        self.assertGreaterEqual(self.verification["natural_landmark_activation_count"], 40)
        self.assertGreaterEqual(self.verification["bitter_coast_tree_activation_count"], 1)
        self.assertGreaterEqual(self.verification["terrain_rock_activation_count"], 10)
        self.assertEqual(self.verification["control_forbidden_distant_activation_count"], 0)
        self.assertEqual(self.verification["refined_forbidden_distant_activation_count"], 0)
        self.assertIn("flora_bc_tree_12", self.verification["natural_landmark_ids"])
        self.assertIn("terrain_rock_bc_17", self.verification["natural_landmark_ids"])

    def test_same_safe_binary_shape_is_preserved(self) -> None:
        self.assertEqual(self.verification["ps3_opd_size_hex"], "0x280578")
        self.assertEqual(self.verification["unsafe_extra_function_descriptors"], 0)
        self.assertEqual(
            self.verification["control"]["panorama_sha256"],
            "3c636968f5f31b4fac6420b4738a96852334d6724c7759d8d8a8f90d1fe2085c",
        )

    def test_memory_and_performance_remain_bounded(self) -> None:
        self.assertGreaterEqual(self.verification["control"]["minimum_available_bytes"], 12 * 1024 * 1024)
        self.assertGreaterEqual(self.verification["refined"]["minimum_available_bytes"], 8 * 1024 * 1024)
        self.assertGreaterEqual(self.verification["refined"]["simulation_fps_average"], 30.0)
        self.assertGreater(self.verification["simulation_fps_delta"], -8.0)

    def test_visual_completion_and_hardware_claims_stay_open(self) -> None:
        self.assertTrue(self.verification["natural_landmark_residency_validated_in_rpcs3"])
        self.assertFalse(self.verification["natural_landmark_visual_gap_closed_in_rpcs3"])
        self.assertFalse(self.verification["panorama_visual_difference_attributed_to_policy"])
        self.assertFalse(self.verification["production_policy_promoted"])
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(self.verification["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(self.verification["physical_ps3_evidence"])
        self.assertFalse(self.verification["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
