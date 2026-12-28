from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1128ViewDistanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1128-view-distance-3072.json").read_text(
                encoding="utf-8"
            )
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], self.report["checks_total"])

    def test_cause_is_view_distance_not_reset_corruption(self) -> None:
        diagnosis = self.report["diagnosis"]
        self.assertFalse(diagnosis["grey_screen_is_boot_failure"])
        self.assertFalse(diagnosis["codex_reset_corruption_observed"])
        self.assertEqual(diagnosis["target_insertions"], 1)
        self.assertEqual(diagnosis["target_rejections"], 0)
        self.assertEqual(diagnosis["target_submission_events"], 512)

    def test_3072_is_promoted_and_materially_reduces_pale_band(self) -> None:
        control = self.report["control_2048"]
        candidate = self.report["accepted_3072"]
        self.assertEqual(self.report["promotion"]["future_ps3_viewing_distance"], 3072)
        self.assertGreaterEqual(candidate["changed_pixels_from_control"], 400_000)
        self.assertGreaterEqual(control["pale_pixels"] - candidate["pale_pixels"], 40_000)
        self.assertGreaterEqual(candidate["capture_available_bytes"], 8 * 1024 * 1024)
        self.assertEqual(candidate["near_missing"], 0)
        self.assertEqual(candidate["far_in_view_missing"], 0)

    def test_4096_is_not_promoted(self) -> None:
        candidate = self.report["accepted_3072"]
        rejected = self.report["rejected_4096"]
        self.assertLess(rejected["pale_pixels"], candidate["pale_pixels"])
        self.assertLess(rejected["capture_available_bytes"], candidate["capture_available_bytes"])

    def test_claim_boundaries_remain_open(self) -> None:
        self.assertFalse(self.report["broad_world_complete"])
        self.assertFalse(self.report["single_player_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["tes3mp_start_to_visible_world_gate_complete"])
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["promotion"]["hardware_package_created"])
        self.assertFalse(self.report["promotion"]["hardware_test_requested"])


if __name__ == "__main__":
    unittest.main()
