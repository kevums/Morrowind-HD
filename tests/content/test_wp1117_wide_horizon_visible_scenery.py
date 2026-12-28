from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1117WideHorizonVisibleSceneryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (
                ROOT
                / "reports/runtime/wp1117-base-morrowind-wide-horizon-visible-scenery-rpcs3-0001/wide-horizon-visible-scenery-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1117-wide-horizon-visible-scenery-classification.json").read_text(encoding="utf-8")
        )

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 11)
        self.assertEqual(self.verification["checks_total"], 11)
        self.assertEqual(self.verification, self.report)

    def test_distant_scenery_owns_gap(self) -> None:
        self.assertTrue(self.verification["distant_scenery_gap_owner_confirmed"])
        self.assertGreaterEqual(self.verification["distant_activation_count"], 60)
        self.assertGreaterEqual(self.verification["distant_structural_activation_count"], 20)
        self.assertIn("ex_nord_house_01", self.verification["distant_structural_ids"])

    def test_pale_region_is_replaced_by_structure(self) -> None:
        self.assertGreater(self.verification["control"]["pale_pixels"], 8_000)
        self.assertEqual(self.verification["expanded"]["pale_pixels"], 0)
        self.assertGreater(
            self.verification["gap_region"]["expanded"]["neutral_structure_pixels"],
            7_000,
        )

    def test_broad_policy_is_not_promoted(self) -> None:
        self.assertTrue(self.verification["checks"]["broad_policy_is_memory_heavy"])
        self.assertFalse(self.verification["broad_4096_policy_production_ready"])
        self.assertLess(self.verification["minimum_reported_available_bytes"], 8 * 1024 * 1024)

    def test_completion_and_hardware_claims_stay_open(self) -> None:
        self.assertFalse(self.verification["broad_world_complete"])
        self.assertFalse(self.verification["single_player_session_complete"])
        self.assertFalse(self.verification["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
