from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays"
    / "sdl2-psl1ght-2.31.0"
    / "wp1055-release-osk-container-after-use.patch"
)
BUILDER = ROOT / "scripts" / "build-sdl2-external-rsx-wp480.sh"
BASELINE_TTY = (
    ROOT
    / "reports"
    / "runtime"
    / "wp1055-owned-goty-canonical-race-traversal-rpcs3-0008"
    / "TTY.log"
)


class OskContainerPostUseReleaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.builder = BUILDER.read_text(encoding="utf-8")
        cls.baseline = BASELINE_TTY.read_text(encoding="utf-8")

    def test_baseline_kept_two_mib_reserved_before_exterior_exhaustion(self) -> None:
        self.assertIn(
            "OPENMW_PS3_WP1053_OSK_CONTAINER schema=1 "
            "stage=reserved bytes=2097152",
            self.baseline,
        )
        self.assertIn(
            "OPENMW_PS3_WP1053_OSK_CONTAINER schema=1 stage=reusable",
            self.baseline,
        )
        self.assertIn("before_available=1286144", self.baseline)
        self.assertIn(
            "Error in DelayedAction _runStandardActivationAction: std::bad_alloc",
            self.baseline,
        )

    def test_release_destroys_container_only_after_osk_unloads(self) -> None:
        self.assertIn("PSL1GHT_DestroyOskContainer();", self.overlay)
        self.assertIn(
            "OPENMW_PS3_WP1055_OSK_CONTAINER_RELEASE schema=1",
            self.overlay,
        )
        self.assertIn('"stage=post_use valid=%u\\n"', self.overlay)

    def test_builder_applies_release_after_name_commit_overlay(self) -> None:
        name_commit = self.builder.index(
            "apply_overlay 'WP-1054 diagnostic OSK name commit'"
        )
        release = self.builder.index(
            "apply_overlay 'WP-1055 post-use OSK container release'"
        )
        self.assertLess(name_commit, release)
        self.assertIn(
            "wp1055-release-osk-container-after-use.patch", self.builder
        )
        self.assertIn(
            "OPENMW_PS3_WP1055_OSK_CONTAINER_RELEASE schema=1",
            self.builder,
        )


if __name__ == "__main__":
    unittest.main()
