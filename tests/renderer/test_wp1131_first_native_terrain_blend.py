from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1131-first-native-terrain-blend.json"


class Wp1131FirstNativeTerrainBlendTest(unittest.TestCase):
    def test_verified_same_executable_first_layer_ab(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertTrue(report["passed"])
        self.assertEqual(report["checks_passed"], report["checks_total"])
        self.assertTrue(report["same_executable_ab"])
        self.assertEqual(report["control"]["terrain_blend_submitted"], 0)
        self.assertEqual(report["candidate"]["terrain_blend_submitted"], 31)
        self.assertEqual(report["candidate"]["terrain_blend_rejected"], 46)
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
