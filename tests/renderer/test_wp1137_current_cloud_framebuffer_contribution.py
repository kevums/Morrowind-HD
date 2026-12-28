from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1137CurrentCloudFramebufferContributionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1137-current-cloud-framebuffer-contribution.json"
            ).read_text(encoding="utf-8")
        )

    def test_current_same_eboot_ab_passes(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], self.report["checks_total"])
        self.assertTrue(self.report["same_executable_control_suppressed_control"])

    def test_cloud_draw_is_present_but_effectively_invisible(self) -> None:
        causal = self.report["causal_result"]
        self.assertTrue(causal["cloud_draw_present_in_controls"])
        self.assertTrue(causal["cloud_draw_removed_in_suppressed_variant"])
        self.assertFalse(causal["missing_environment_geometry_owner"])
        self.assertFalse(causal["visible_cloud_texture_restored"])
        self.assertIn("one-to-two-LSB", self.report["classification"])

    def test_physical_and_tes3mp_claims_remain_open(self) -> None:
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertIn(
            "physical single-player start-to-visible-world remains open",
            self.report["remaining_gaps"],
        )
        self.assertIn(
            "TES3MP start-to-visible-world remains separately parked",
            self.report["remaining_gaps"],
        )


if __name__ == "__main__":
    unittest.main()
