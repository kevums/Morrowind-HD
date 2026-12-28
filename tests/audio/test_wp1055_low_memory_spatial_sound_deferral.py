from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/"
    "wp1055-ps3-low-memory-spatial-sound-deferral.patch"
)
BASELINE_TTY = ROOT / (
    "reports/runtime/"
    "wp1055-owned-goty-canonical-race-traversal-rpcs3-0019/TTY.log"
)


class LowMemorySpatialSoundDeferralTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.baseline = BASELINE_TTY.read_text(encoding="utf-8")

    def test_baseline_attempts_optional_dock_sound_below_memory_floor(self) -> None:
        self.assertIn(
            "Failed to load audio from sound/fx/envrn/dockcreak.wav: std::bad_alloc",
            self.baseline,
        )

    def test_spatial_loads_preserve_eight_mib_reserve(self) -> None:
        self.assertIn(
            "sPs3SpatialSoundReserveBytes\n+            = 8u * 1024u * 1024u",
            self.overlay,
        )
        self.assertEqual(self.overlay.count("if (!allowPs3SpatialSoundLoad())"), 3)
        self.assertIn(
            "OPENMW_PS3_SPATIAL_SOUND_MEMORY_POLICY schema=1 result=suppress",
            self.overlay,
        )

    def test_memory_probe_is_bounded_to_half_a_hertz(self) -> None:
        self.assertIn("sPs3SpatialSoundRetrySeconds = 2.0f", self.overlay)
        self.assertIn("mPs3SpatialSoundRetrySeconds > 0.0f", self.overlay)
        self.assertIn("mPs3SpatialSoundRetrySeconds - duration", self.overlay)
        self.assertIn("mPs3SpatialSoundLoadAllowed", self.overlay)


if __name__ == "__main__":
    unittest.main()
