from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp889-ps3-sdl-gamepad-action-diagnostic.patch"
BLEND_CONTRACT = ROOT / "platform" / "ps3" / "renderer" / "NativeWorldBackend.hpp"
UI_BRIDGE = ROOT / "platform" / "ps3" / "osg" / "OsgMyGuiBridge.cpp"
RSX_BACKEND = ROOT / "platform" / "ps3" / "rsx" / "RsxNativeWorldBackend.cpp"
STAGE_TOOL = ROOT / "tools" / "stage_owned_goty_sdl_gamepad_actions_rpcs3_wp889.py"
RUNNER = ROOT / "scripts" / "run-owned-goty-sdl-gamepad-actions-rpcs3-wp889.ps1"
REPORT = ROOT / "reports" / "dependencies" / "wp889-sdl-gamepad-actions-certification.json"


class SdlGamepadActionsEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.blend_contract = BLEND_CONTRACT.read_text(encoding="utf-8")
        cls.ui_bridge = UI_BRIDGE.read_text(encoding="utf-8")
        cls.rsx_backend = RSX_BACKEND.read_text(encoding="utf-8")
        cls.stage_tool = STAGE_TOOL.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))

    def test_opt_in_probe_uses_normal_sdl_controller_actions(self) -> None:
        self.assertIn("wp889-sdl-gamepad-actions.enabled", self.overlay)
        self.assertIn("mControllerManager->axisMoved", self.overlay)
        self.assertIn("SDL_CONTROLLER_AXIS_LEFTY", self.overlay)
        self.assertIn("mControllerManager->buttonPressed", self.overlay)
        self.assertIn("SDL_CONTROLLER_BUTTON_B", self.overlay)
        self.assertIn("A_MoveForwardBackward", self.overlay)
        self.assertIn("A_Inventory", self.overlay)
        self.assertNotIn("setNativeActionValue(A_MoveForwardBackward", self.overlay)
        self.assertNotIn("setNativeActionValue(A_Inventory", self.overlay)

    def test_inventory_preview_supports_premultiplied_alpha(self) -> None:
        self.assertIn("PremultipliedAlpha", self.blend_contract)
        self.assertIn("osg::BlendFunc::ONE", self.ui_bridge)
        self.assertIn("osg::BlendFunc::ONE_MINUS_SRC_ALPHA", self.ui_bridge)
        self.assertIn("NativeBlendMode::PremultipliedAlpha", self.ui_bridge)
        self.assertIn("premultiplied ? GCM_ONE : GCM_SRC_ALPHA", self.rsx_backend)

    def test_owner_stage_has_no_lua_movement_driver(self) -> None:
        self.assertIn('"lua_control_writes_enabled": False', self.stage_tool)
        self.assertIn('"direct_position_write_enabled": False', self.stage_tool)
        self.assertNotIn("force_player_movement_after_seconds=", self.stage_tool)
        self.assertIn("SDL_GAMEPAD_SENTINEL_PATH", self.stage_tool)

    def test_runner_requires_movement_inventory_and_post_action_frame(self) -> None:
        self.assertIn("movement_displacement", self.runner)
        self.assertIn("inventory_gui_mode_observed", self.runner)
        self.assertIn("post_action_presentation_observed", self.runner)
        self.assertIn("diagnostic_failure_lines", self.runner)
        self.assertIn("wp889_gate_passed", self.runner)

    def test_failed_candidate_identified_the_blend_boundary(self) -> None:
        failed = self.report["failed_candidate"]
        self.assertIn(
            "UnsupportedBlendState (status 4)",
            failed["failure"],
        )
        self.assertTrue(failed["inventory_press_observed"])
        self.assertFalse(failed["inventory_release_observed"])
        self.assertFalse(failed["diagnostic_complete_observed"])

    def test_v169_strict_gate_passed(self) -> None:
        result = self.report["passing_run"]
        self.assertEqual(self.report["work_package"], "WP-889")
        self.assertTrue(result["base_gate_passed"])
        self.assertTrue(result["native_world_present_gate_passed"])
        self.assertTrue(result["native_world_readback_gate_passed"])
        self.assertTrue(result["owned_goty_gate_passed"])
        self.assertTrue(result["third_person_gate_passed"])
        self.assertTrue(result["movement_begin_observed"])
        self.assertTrue(result["movement_complete_observed"])
        self.assertGreaterEqual(result["movement_displacement"], 1.0)
        self.assertTrue(result["inventory_gui_mode_observed"])
        self.assertTrue(result["post_action_presentation_observed"])
        self.assertGreater(result["post_action_frame_world_draws"], 0)
        self.assertEqual(result["fatal_lines"], 0)
        self.assertTrue(result["wp889_gate_passed"])


if __name__ == "__main__":
    unittest.main()
