from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1056-ps3-race-preview-memory-floor.patch"
)
BASELINE_TTY = ROOT / (
    "reports/runtime/"
    "wp1055-owned-goty-canonical-race-traversal-rpcs3-0025/TTY.log"
)


class RacePreviewMemoryFloorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.baseline = BASELINE_TTY.read_text(encoding="utf-8")

    def test_baseline_preview_succeeds_but_leaves_unsafe_memory(self) -> None:
        self.assertIn("stage=before_animation", self.baseline)
        self.assertIn("available=2072576", self.baseline)
        self.assertIn("stage=animation_ready", self.baseline)
        self.assertIn("available=368640", self.baseline)

    def test_preview_requires_six_mib_before_model_construction(self) -> None:
        self.assertIn("6u * 1024u * 1024u", self.overlay)
        self.assertIn("memory.available >= ps3CharacterPreviewMemoryFloorBytes", self.overlay)
        self.assertIn("deferPs3CharacterPreviewForMemory()", self.overlay)
        self.assertIn("if (traceMemory && deferPs3CharacterPreviewForMemory())", self.overlay)

    def test_deferral_is_explicit_and_uses_existing_functional_fallback(self) -> None:
        self.assertIn("stage=animation_deferred", self.overlay)
        self.assertIn("reserve=%u", self.overlay)
        self.assertIn("throw std::bad_alloc()", self.overlay)


if __name__ == "__main__":
    unittest.main()
