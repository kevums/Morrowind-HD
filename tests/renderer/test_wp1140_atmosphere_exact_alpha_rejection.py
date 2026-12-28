from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1140AtmosphereExactAlphaRejectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1140-atmosphere-exact-alpha-rejection.json"
            ).read_text(encoding="utf-8")
        )

    def test_experiment_passes_but_candidate_is_rejected(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], self.report["checks_total"])
        self.assertFalse(self.report["candidate_accepted"])
        self.assertFalse(self.report["release_behavior_promoted"])

    def test_zero_material_alpha_is_classified(self) -> None:
        causal = self.report["causal_result"]
        self.assertFalse(causal["material_emission_alpha_usable_for_atmosphere_fade"])
        self.assertTrue(causal["vertex_pass_color_alpha_path_already_proven"])
        self.assertTrue(causal["world_geometry_and_depth_preserved"])

    def test_claim_boundaries_remain_open(self) -> None:
        self.assertFalse(self.report["physical_ps3_evidence"])
        self.assertFalse(self.report["completion_claimed"])
        self.assertIn(
            "physical single-player start-to-visible-world remains open",
            self.report["remaining_gaps"],
        )


if __name__ == "__main__":
    unittest.main()
