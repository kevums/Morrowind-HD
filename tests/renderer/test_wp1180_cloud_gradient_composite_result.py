from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1180CloudGradientCompositeResultTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1180-cloud-gradient-composite.json").read_text(
                encoding="utf-8"
            )
        )

    def test_experiment_passes_but_candidate_is_rejected(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], self.report["checks_total"])
        self.assertFalse(self.report["candidate_accepted"])
        self.assertFalse(self.report["release_behavior_promoted"])
        self.assertTrue(self.report["diagnostic_sentinel_retained"])

    def test_cloud_and_geometry_regressions_are_recorded(self) -> None:
        causal = self.report["causal_result"]
        self.assertFalse(causal["candidate_visible_cloud_texture_restored"])
        self.assertFalse(causal["candidate_foreground_tree_preserved"])
        self.assertFalse(causal["candidate_world_geometry_preserved"])
        self.assertFalse(causal["candidate_release_safe"])
        self.assertTrue(causal["wp1141_release_atmosphere_retained"])

    def test_claim_boundaries_remain_open(self) -> None:
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["hardware_test_requested"])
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
