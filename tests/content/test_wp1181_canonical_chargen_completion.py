from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1181-ps3-canonical-chargen-completion.patch"


class CanonicalChargenCompletionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")

    def test_route_is_controller_driven_and_single_player_scoped(self) -> None:
        for token in (
            "SDL_CONTROLLER_BUTTON_DPAD_DOWN",
            "SDL_CONTROLLER_BUTTON_A",
            "SDL_CONTROLLER_BUTTON_X",
            "SDL_CONTROLLER_AXIS_LEFTY",
            "ordinary_controller_route=1",
            "direct_class_setter=0",
            "direct_birthsign_setter=0",
            "direct_gui_callback=0",
            "direct_position_write=0",
            "direct_teleport=0",
            "console=0",
        ):
            self.assertIn(token, self.overlay)
        self.assertNotIn("OpenMWPS3::Tes3mp", self.overlay)

    def test_post_review_axis_is_sustained_for_the_measurement_window(self) -> None:
        self.assertIn(
            "mPs3CanonicalChargenCompletionStage != 15",
            self.overlay,
        )
        stage = self.overlay.index(
            "mPs3CanonicalChargenCompletionStage == 15"
        )
        release = self.overlay.index(
            "stage=post_review_move_release", stage
        )
        sustained = self.overlay.index(
            "SDL_CONTROLLER_AXIS_LEFTY, -16000", stage
        )
        self.assertLess(sustained, release)

    def test_post_review_message_is_confirmed_through_controller_input(self) -> None:
        for token in (
            "stage=post_review_message_confirm_press button=a",
            "stage=post_review_message_confirm_release button=a",
            "SDL_CONTROLLER_BUTTON_A, true",
            "SDL_CONTROLLER_BUTTON_A, false",
            "isInteractiveMessageBoxActive()",
            "mPs3CanonicalChargenMessageConfirmAttempts < 8",
            "++mPs3CanonicalChargenMessageConfirmAttempts",
            "std::find(mCurrentModals.begin(), mCurrentModals.end(), input)",
            "!= mCurrentModals.end()",
            "mPs3CanonicalChargenCompletionStage == -18",
            "mPs3CanonicalChargenCompletionStage == -19",
        ):
            self.assertIn(token, self.overlay)

    def test_host_gate_requires_real_displacement(self) -> None:
        runner = (
            ROOT / "scripts/run-canonical-chargen-completion-rpcs3-wp1181.ps1"
        ).read_text(encoding="utf-8")
        self.assertIn("$displacement -gt 1.0", runner)
        self.assertIn("wp1181_post_review_input_functional", runner)


if __name__ == "__main__":
    unittest.main()
