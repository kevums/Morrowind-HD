from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1133-terrain-blend-layer-isolation.json"


class Wp1133TerrainBlendLayerIsolationTest(unittest.TestCase):
    def test_second_layer_promoted_and_third_rejected(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertTrue(report["passed"])
        self.assertEqual(report["checks_passed"], report["checks_total"])
        self.assertEqual(report["second_layer_candidate"]["decision"], "promote")
        self.assertEqual(report["second_layer_candidate"]["terrain_blend_submitted"], 54)
        self.assertEqual(report["third_layer_candidate"]["terrain_blend_submitted"], 68)
        self.assertEqual(
            report["third_layer_candidate"]["frame"]["saturated_sky_streak_pixels"], 128
        )
        self.assertEqual(report["deep_census"]["remaining_after_third"], 9)
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
