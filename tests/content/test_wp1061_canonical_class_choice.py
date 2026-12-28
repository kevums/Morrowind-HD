from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / (
    "overlays/openmw-0.51.0/wp1061-ps3-canonical-class-choice.patch"
)


class CanonicalClassChoiceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.added = "\n".join(
            line[1:]
            for line in cls.overlay.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        )

    def test_is_opt_in_and_excluded_from_physical_payloads(self) -> None:
        self.assertIn("wp1061-canonical-class-choice.enabled", self.added)
        self.assertIn("mPs3CanonicalClassChoiceEnabled", self.added)
        self.assertIn("physical_payload=0", self.added)

    def test_uses_owned_customs_door_and_class_script_locations(self) -> None:
        for evidence in (
            'Ps3CanonicalClassDoorRef\n            = "chargen customs door"',
            'Ps3CanonicalClassNpcRef\n            = "chargen class"',
            'Ps3CanonicalClassOfficeCell\n            = "Seyda Neen, Census and Excise Office"',
            "Ps3CanonicalClassDoorX = -9977.931641F",
            "Ps3CanonicalClassDoorY = -72344.320313F",
            "Ps3CanonicalClassGuardGoalX = -9944.0F",
            "Ps3CanonicalClassGuardGoalY = -72481.0F",
            "Ps3CanonicalClassNpcX = 242.300842F",
            "Ps3CanonicalClassNpcY = -111.058197F",
            "Ps3CanonicalClassNpcTriggerDistance = 90.0F",
        ):
            self.assertIn(evidence, self.added)

    def test_progresses_only_through_ordinary_controller_events(self) -> None:
        self.assertIn("sendPs3ControllerToward", self.added)
        self.assertIn("SDL_CONTROLLER_AXIS_RIGHTX", self.added)
        self.assertIn("SDL_CONTROLLER_AXIS_RIGHTY", self.added)
        self.assertIn("SDL_CONTROLLER_BUTTON_A, true", self.added)
        self.assertIn("SDL_CONTROLLER_BUTTON_A, false", self.added)
        self.assertIn("ordinary_controller_route=1", self.added)

    def test_requires_authored_class_menu_before_completion(self) -> None:
        class_mode = self.added.index("containsMode(MWGui::GM_Class)")
        complete = self.added.index("OPENMW_PS3_WP1061_CLASS_CHOICE_COMPLETE")
        self.assertLess(class_mode, complete)
        self.assertIn("class_npc_trigger_hold", self.added)
        self.assertIn("class_npc_triggered=1", self.added)
        self.assertIn("writePs3CanonicalClassChoiceReadyMarker", self.added)

    def test_does_not_bypass_owned_scripts_or_world_transitions(self) -> None:
        for forbidden in (
            "pushGuiMode(GM_Class)",
            "EnableClassMenu",
            "setClass(",
            "PositionCell",
            "setActorPosition",
            "teleportPlayer",
            "executeConsole",
        ):
            self.assertNotIn(forbidden, self.added)
        self.assertIn("direct_position_write=0", self.added)
        self.assertIn("direct_teleport=0", self.added)
        self.assertIn("direct_gui_callback=0", self.added)
        self.assertIn("console=0", self.added)

    def test_prioritizes_and_preserves_the_required_transition_door(self) -> None:
        transition = self.added.index("leftTransition")
        skeleton = self.overlay.index(
            "const bool leftCollisionSkeleton", transition
        )
        self.assertLess(transition, skeleton)
        self.assertIn("ps3ChargenTransitionReference(reference.mPtr)", self.added)
        self.assertIn('"chargen customs door"', self.added)


if __name__ == "__main__":
    unittest.main()
