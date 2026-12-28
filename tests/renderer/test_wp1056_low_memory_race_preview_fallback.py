from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1056-ps3-low-memory-race-preview-fallback.patch"
)
BASELINE_TTY = ROOT / (
    "reports/runtime/"
    "wp1055-owned-goty-canonical-race-traversal-rpcs3-0023/TTY.log"
)


class LowMemoryRacePreviewFallbackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.baseline = BASELINE_TTY.read_text(encoding="utf-8")

    def test_baseline_localizes_failure_to_optional_preview_animation(self) -> None:
        self.assertIn("stage=before_animation", self.baseline)
        self.assertIn("stage=animation_failed", self.baseline)
        self.assertIn("available=1417216", self.baseline)

    def test_only_bad_alloc_from_preview_is_recovered(self) -> None:
        self.assertIn("catch (const std::bad_alloc&)", self.overlay)
        self.assertIn("mPreviewRenderingAvailable = false", self.overlay)
        self.assertIn("reason=low_memory model=disabled selection=enabled", self.overlay)
        self.assertIn("catch (...)", self.overlay)

    def test_selection_data_updates_without_rebuilding_model(self) -> None:
        self.assertIn("void RaceSelectionPreview::setPrototypeData", self.overlay)
        self.assertIn("mBase = proto", self.overlay)
        self.assertIn("mPreview->setPrototypeData(record)", self.overlay)
        self.assertIn("if (!mPreviewRenderingAvailable)", self.overlay)

    def test_preview_texture_is_only_attached_after_successful_model_build(self) -> None:
        self.assertIn("if (mPreviewRenderingAvailable)", self.overlay)
        self.assertIn("mPreview->getTexture()", self.overlay)
        self.assertIn("mPreviewImage->setRenderItemTexture", self.overlay)


if __name__ == "__main__":
    unittest.main()
