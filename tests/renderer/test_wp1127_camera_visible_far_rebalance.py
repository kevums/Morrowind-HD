from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1127CameraVisibleFarRebalanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1127-camera-visible-far-rebalance.json").read_text(
                encoding="utf-8"
            )
        )
        cls.stage = json.loads(
            (
                ROOT
                / "artifacts/diagnostics/wp1127-owned-base-morrowind-camera-visible-far-rebalance-rpcs3-v1/result.json"
            ).read_text(encoding="utf-8")
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], 20)
        self.assertEqual(self.report["checks_total"], 20)

    def test_capture_time_residency_becomes_complete(self) -> None:
        control = self.report["control"]
        candidate = self.report["candidate"]
        self.assertEqual(control["capture_residents"], 168)
        self.assertEqual(candidate["capture_residents"], 189)
        self.assertEqual(control["missing_near"], 2)
        self.assertEqual(candidate["missing_near"], 0)
        self.assertEqual(control["in_view_far_missing"], 15)
        self.assertEqual(candidate["in_view_far_missing"], 0)
        self.assertEqual(candidate["in_view_far_residents"], 39)

    def test_rebalance_is_far_only_and_bounded(self) -> None:
        candidate = self.report["candidate"]
        self.assertEqual(candidate["rebalance_count"], 20)
        self.assertEqual(candidate["rebalance_retired_total"], 131)
        self.assertGreater(candidate["minimum_rebalanced_retirement_distance"], 2048.0)
        self.assertEqual(self.stage["camera_view_rebalance_retirement_budget"], 8)
        self.assertEqual(self.stage["camera_view_hysteresis_radians"], 0.25)

    def test_memory_and_performance_boundary_is_preserved(self) -> None:
        candidate = self.report["candidate"]
        self.assertGreaterEqual(candidate["capture_available_bytes"], 8_388_608)
        self.assertGreaterEqual(
            candidate["minimum_successful_activation_available_bytes"], 8_388_608
        )
        self.assertGreaterEqual(candidate["simulation_fps_average"], 30.0)
        self.assertFalse(self.stage["activation_memory_floor_lowered"])
        self.assertEqual(self.stage["exterior_active_grid_radius"], 1)

    def test_pale_band_is_not_misclassified_as_closed(self) -> None:
        self.assertEqual(
            self.report["classification"],
            "camera_visible_residency_complete_but_pale_band_persists",
        )
        self.assertGreaterEqual(self.report["control"]["pale_band_pixels"], 100_000)
        self.assertGreaterEqual(self.report["candidate"]["pale_band_pixels"], 100_000)
        self.assertFalse(self.report["broad_world_complete"])

    def test_binary_and_claim_boundaries(self) -> None:
        self.assertEqual(
            self.report["eboot_sha256"],
            "8e114a6e3f22a663fcc6b4d69fdfdd8abfdf8267ed077689f6fdb278c3d185ef",
        )
        self.assertEqual(self.report["ps3_opd_size_hex"], "0x2805c0")
        self.assertFalse(self.report["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
