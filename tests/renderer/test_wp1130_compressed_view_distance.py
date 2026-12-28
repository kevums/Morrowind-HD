from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1130CompressedViewDistanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1130-compressed-view-distance-4096.json"
            ).read_text(encoding="utf-8")
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], 20)
        self.assertEqual(self.report["checks_total"], 20)
        self.assertTrue(all(self.report["checks"].values()))

    def test_same_eboot_ab_promotes_4096(self) -> None:
        control = self.report["control_3072"]
        candidate = self.report["accepted_4096"]
        self.assertEqual(control["eboot_sha256"], candidate["eboot_sha256"])
        self.assertEqual(self.report["promotion"]["future_ps3_viewing_distance"], 4096)
        self.assertGreater(candidate["changed_pixels_from_control"], 400_000)

    def test_far_plane_artifacts_are_reduced(self) -> None:
        control = self.report["control_3072"]
        candidate = self.report["accepted_4096"]
        self.assertGreaterEqual(control["pale_pixels"] - candidate["pale_pixels"], 10_000)
        self.assertGreaterEqual(
            control["lower_frame_pale_pixels"]
            - candidate["lower_frame_pale_pixels"],
            5_000,
        )

    def test_capture_memory_and_performance_are_bounded(self) -> None:
        control = self.report["control_3072"]
        candidate = self.report["accepted_4096"]
        self.assertGreaterEqual(candidate["capture_available_bytes"], 8 * 1024 * 1024)
        self.assertGreaterEqual(
            candidate["capture_available_bytes"], control["capture_available_bytes"]
        )
        self.assertGreaterEqual(candidate["simulation_fps_average"], 30.0)
        self.assertGreaterEqual(
            candidate["terminal_available_bytes"] + 512 * 1024,
            control["terminal_available_bytes"],
        )

    def test_compressed_residency_and_populated_frame_remain(self) -> None:
        candidate = self.report["accepted_4096"]
        self.assertLess(candidate["cabin_texture_native_bytes"], 2 * 1024 * 1024)
        self.assertGreater(candidate["exterior_nonblack_pixels"], 900_000)
        self.assertGreater(candidate["exterior_world_nonblack_pixels"], 690_000)

    def test_claim_boundaries_remain_open(self) -> None:
        self.assertFalse(self.report["broad_world_complete"])
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["promotion"]["hardware_package_created"])
        self.assertFalse(self.report["promotion"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
