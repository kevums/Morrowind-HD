from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1125NearMixedDetailPriorityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1125-near-mixed-detail-priority.json").read_text(
                encoding="utf-8"
            )
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1125-owned-base-morrowind-near-mixed-detail-priority-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], 17)
        self.assertEqual(self.report["checks_total"], 17)

    def test_near_mixed_detail_starvation_is_repaired(self) -> None:
        control = self.report["control"]["activation"]
        refined = self.report["refined"]["activation"]
        self.assertEqual(control["near_activation_count"], 53)
        self.assertEqual(refined["near_activation_count"], 96)
        self.assertEqual(control["nonvisible_near_activation_count"], 0)
        self.assertEqual(refined["nonvisible_near_activation_count"], 59)
        self.assertEqual(control["flora_bc_fern_01_activation_count"], 0)
        self.assertEqual(refined["flora_bc_fern_01_activation_count"], 1)

    def test_ordering_is_checked_per_fixed_player_position(self) -> None:
        refined = self.report["refined"]["activation"]
        self.assertEqual(refined["near_after_far_within_position_count"], 0)
        self.assertEqual(refined["near_after_far_global_count"], 8)
        self.assertGreater(refined["far_activation_count"], 0)

    def test_memory_performance_and_residency_are_bounded(self) -> None:
        refined = self.report["refined"]
        self.assertGreaterEqual(
            refined["activation"]["minimum_available_before_activation_bytes"],
            8 * 1024 * 1024,
        )
        self.assertGreaterEqual(refined["maximum_exterior_residents"], 160)
        self.assertGreaterEqual(refined["simulation_fps_average"], 30.0)

    def test_foreground_panorama_changes(self) -> None:
        difference = self.report["image_difference"]
        self.assertGreaterEqual(difference["differing_pixels"], 400_000)
        self.assertGreaterEqual(difference["lower_half_differing_pixels"], 390_000)
        self.assertGreaterEqual(difference["lower_half_dark_world_pixels_added"], 3_000)

    def test_production_contract_preserves_scope(self) -> None:
        self.assertTrue(self.stage["production_behavior_changed"])
        self.assertFalse(self.stage["diagnostic_only"])
        self.assertTrue(self.stage["near_mixed_detail_first"])
        self.assertTrue(self.stage["far_visible_scenery_second"])
        self.assertEqual(self.stage["near_mixed_detail_radius"], 2048.0)
        self.assertEqual(self.stage["activation_budget"], 8)
        self.assertEqual(self.stage["activation_memory_floor_bytes"], 8388608)
        self.assertEqual(self.stage["exterior_active_grid_radius"], 1)
        self.assertTrue(self.stage["retirement_policy_preserved"])
        self.assertEqual(
            self.stage["only_payload_changes_from_wp1121_marsh_source"],
            ["USRDIR/EBOOT.BIN"],
        )

    def test_binary_and_claim_boundaries(self) -> None:
        self.assertEqual(
            self.report["eboot_sha256"],
            "3c58e2bfd3c01279b0523c53a9bfb1fe8e84ca3e4efc7584b64d6296be8313b3",
        )
        self.assertEqual(self.report["ps3_opd_size_hex"], "0x280578")
        self.assertFalse(self.report["broad_world_complete"])
        self.assertFalse(self.report["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
