from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1056-ps3-chargen-world-suspension.patch"
)
BASELINE_TTY = ROOT / (
    "reports/runtime/"
    "wp1055-owned-goty-canonical-race-traversal-rpcs3-0022/TTY.log"
)


class ChargenWorldSuspensionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.baseline = BASELINE_TTY.read_text(encoding="utf-8")

    def test_baseline_builds_rtt_but_exhausts_character_model_memory(self) -> None:
        self.assertIn(
            "OPENMW_PS3_RACE_PREVIEW_CONFIG schema=1 width=256 height=256",
            self.baseline,
        )
        self.assertIn(
            "Error: Failed to create chargen window: std::bad_alloc", self.baseline
        )

    def test_full_screen_chargen_retires_only_non_actor_world_references(self) -> None:
        self.assertIn("mPs3ChargenWorldSuspended", self.overlay)
        self.assertIn("reference.mPtr.getClass().isActor()", self.overlay)
        self.assertIn("removeObjectFromScene(reference.mPtr, true)", self.overlay)
        self.assertIn("if (mPs3ChargenWorldSuspended)", self.overlay)

    def test_suspend_and_resume_flush_resources_and_report_memory(self) -> None:
        self.assertIn("clearNativeWorldResourceCache()", self.overlay)
        self.assertIn("flushUnrefQueueAndWait()", self.overlay)
        self.assertIn("getResourceSystem()->clearCache()", self.overlay)
        self.assertIn("malloc_trim(0)", self.overlay)
        self.assertIn("OPENMW_PS3_CHARGEN_WORLD_SUSPENSION schema=1", self.overlay)

    def test_race_preview_restores_world_on_close_or_exception(self) -> None:
        self.assertGreaterEqual(
            self.overlay.count("setPs3ChargenWorldSuspended(false)"), 2
        )
        self.assertIn("catch (...)", self.overlay)
        self.assertIn("setPs3ChargenWorldSuspended(true)", self.overlay)

    def test_race_preview_reports_each_allocation_stage_without_per_frame_io(self) -> None:
        for stage in (
            "before_animation",
            "animation_failed",
            "animation_ready",
            "setup_failed",
            "setup_ready",
            "redraw_failed",
            "redraw_ready",
        ):
            self.assertIn(f'tracePs3CharacterPreviewMemory("{stage}")', self.overlay)
        self.assertIn("const bool traceMemory = renderHeadOnly()", self.overlay)
        self.assertIn("OPENMW_PS3_CHARACTER_PREVIEW_MEMORY schema=1", self.overlay)


if __name__ == "__main__":
    unittest.main()
