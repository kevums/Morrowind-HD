from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1139AtmosphereManualFadeResultTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1139-atmosphere-manual-fade.json").read_text(
                encoding="utf-8"
            )
        )

    def test_candidate_is_accepted_but_not_yet_promoted(self) -> None:
        self.assertTrue(self.report["passed"])
        self.assertEqual(self.report["checks_passed"], self.report["checks_total"])
        self.assertTrue(self.report["candidate_accepted"])
        self.assertFalse(self.report["release_behavior_promoted"])

    def test_gradient_restores_desktop_contract(self) -> None:
        causal = self.report["causal_result"]
        self.assertTrue(causal["fog_colored_clear_is_normal_desktop_behavior"])
        self.assertTrue(causal["manual_atmosphere_fade_effective"])
        self.assertTrue(causal["world_geometry_and_depth_preserved"])
        self.assertFalse(causal["missing_environment_geometry_owner"])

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
