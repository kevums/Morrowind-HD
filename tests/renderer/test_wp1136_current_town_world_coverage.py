from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "reports/renderer/wp1136-current-town-world-coverage.json"


class Wp1136CurrentTownWorldCoverageTest(unittest.TestCase):
    def test_current_town_is_populated_without_old_slicing(self) -> None:
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertTrue(report["passed"])
        self.assertEqual(report["checks_passed"], report["checks_total"])
        self.assertTrue(report["same_executable_camera_ab"])
        self.assertEqual(
            report["old_town"]["metrics"]["large_horizontal_discontinuity_count"], 6
        )
        self.assertEqual(
            report["current_town"]["metrics"]["large_horizontal_discontinuity_count"],
            0,
        )
        self.assertEqual(report["current_town"]["terrain_census"][6], 62)
        self.assertIn("multiple complete buildings and walls", report["current_town"]["visual_inspection"])
        self.assertFalse(report["completion_claimed"])
        self.assertFalse(report["physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
