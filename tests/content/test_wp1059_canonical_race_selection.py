from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1059-ps3-canonical-race-selection.patch"
)


class CanonicalRaceSelectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.added = "\n".join(
            line[1:]
            for line in cls.overlay.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        )

    def test_is_opt_in_and_excluded_from_physical_payloads(self) -> None:
        self.assertIn("wp1059-canonical-race-selection.enabled", self.added)
        self.assertIn("physical_payload=0", self.added)
        self.assertIn("mPs3CanonicalRaceSelectionEnabled", self.added)

    def test_accepts_through_the_existing_controller_handler(self) -> None:
        self.assertIn("SDL_CONTROLLER_BUTTON_X, true", self.added)
        self.assertIn("SDL_CONTROLLER_BUTTON_X, false", self.added)
        self.assertIn("route=sdl_controller_button", self.added)
        self.assertIn("ordinary_controller_button=1", self.added)

    def test_releases_the_button_after_the_synchronous_dialog_change(self) -> None:
        race_closed = self.added.index(
            "!windowManager->containsMode(MWGui::GM_Race)"
        )
        release = self.added.index("SDL_CONTROLLER_BUTTON_X, false", race_closed)
        complete = self.added.index("OPENMW_PS3_WP1059_RACE_SELECTION_COMPLETE")
        self.assertLess(release, complete)

    def test_requires_the_canonical_first_time_world_transition(self) -> None:
        self.assertIn("stage=race_committed_world_resumed", self.added)
        self.assertIn("stage=race_stage_advanced", self.added)
        self.assertIn('continuingDirectlyToClass ? "class_choice" : "world"', self.added)
        self.assertIn("writePs3CanonicalRaceSelectionReadyMarker", self.added)

    def test_preserves_collision_and_skips_idle_scene_maintenance(self) -> None:
        self.assertIn("ps3ExteriorCollisionSkeleton(reference.mPtr)", self.added)
        self.assertIn("collision_skeleton_preserved=%u", self.added)
        self.assertIn("scene_preloader_skipped=%u", self.added)
        self.assertIn("if (mPs3ChargenWorldSuspended)", self.added)

    def test_does_not_bypass_the_race_ui_or_engine(self) -> None:
        for forbidden in (
            "setPlayerRace(",
            "onOkClicked(",
            "onRaceDialogDone(",
            "pushGuiMode(GM_Class)",
            "PositionCell",
            "teleportPlayer",
        ):
            self.assertNotIn(forbidden, self.added)
        self.assertIn("direct_race_setter=0", self.added)
        self.assertIn("direct_gui_callback=0", self.added)
        self.assertIn("console=0", self.added)


if __name__ == "__main__":
    unittest.main()
