from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1055-ps3-low-memory-race-preview.patch"
)
BASELINE_TTY = ROOT / (
    "reports/runtime/"
    "wp1055-owned-goty-canonical-race-traversal-rpcs3-0020/TTY.log"
)


class LowMemoryRacePreviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.baseline = BASELINE_TTY.read_text(encoding="utf-8")

    def test_baseline_reaches_vanilla_script_but_exhausts_race_ui_memory(self) -> None:
        self.assertIn("AiTravel: -8914, -73093, 126", self.baseline)
        self.assertIn(
            "Error: Failed to create chargen window: std::bad_alloc", self.baseline
        )

    def test_ps3_preview_reduces_rtt_area_by_seventy_five_percent(self) -> None:
        self.assertIn("raceSelectionPreviewSize = 256", self.overlay)
        self.assertIn("raceSelectionPreviewSize = 512", self.overlay)
        self.assertIn(
            "OPENMW_PS3_RACE_PREVIEW_CONFIG schema=1 width=256 height=256",
            self.overlay,
        )


if __name__ == "__main__":
    unittest.main()
