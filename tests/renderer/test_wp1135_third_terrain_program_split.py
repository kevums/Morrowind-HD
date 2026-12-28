from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1135-third-terrain-program-split.json"
BRIDGE = ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"


class Wp1135ThirdTerrainProgramSplitTest(unittest.TestCase):
    def test_write_normals_is_larger_safe_subset(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertTrue(report["passed"])
        self.assertEqual(report["checks_passed"], report["checks_total"])
        self.assertTrue(report["same_executable_ab"])
        self.assertEqual(report["exact_only"]["third_layer_increment"], 6)
        self.assertEqual(report["write_normals_only"]["third_layer_increment"], 8)
        self.assertEqual(
            report["write_normals_only"]["frame"]["saturated_sky_streak_pixels"], 0
        )
        self.assertEqual(report["combined"]["frame"]["saturated_sky_streak_pixels"], 128)
        self.assertEqual(
            report["write_normals_only"]["decision"],
            "promote as the larger independently safe subset",
        )
        self.assertFalse(report["physical_ps3_evidence"])

    def test_cell_selector_is_fail_closed_and_hash_pinned(self) -> None:
        source = BRIDGE.read_text(encoding="utf-8")
        for token in (
            "wp1134-terrain-blend-third-exact.enabled",
            "wp1134-terrain-blend-third-write-normals.enabled",
            "Wp1134ThirdLayerProgramSelection::Invalid",
            "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8",
            "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7",
        ):
            self.assertIn(token, source)
        self.assertIn("exact && writeNormals", source)


if __name__ == "__main__":
    unittest.main()
