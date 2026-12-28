from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays"
    / "openmw-0.51.0"
    / "wp1054-ps3-canonical-name-commit-trace.patch"
)


class CanonicalNameTraceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")

    def test_trace_is_ps3_only(self) -> None:
        self.assertGreaterEqual(cls_count := self.overlay.count("#if defined(__PSL1GHT__)"), 3)
        self.assertEqual(cls_count, self.overlay.count("#endif"))

    def test_name_contents_are_not_logged(self) -> None:
        marker = "stage=name_committed bytes=%u"
        self.assertIn(marker, self.overlay)
        marker_line = next(line for line in self.overlay.splitlines() if marker in line)
        self.assertNotIn("%s", marker_line)
        self.assertNotIn("mPlayerName.c_str()", self.overlay)

    def test_name_stage_and_race_dialog_have_separate_markers(self) -> None:
        self.assertIn("stage=name_stage_advanced", self.overlay)
        self.assertIn("stage=race_dialog_visible", self.overlay)
        self.assertIn("creation_stage=%d", self.overlay)


if __name__ == "__main__":
    unittest.main()
