from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "overlays/openmw-0.51.0/wp1182-ps3-post-chargen-visible-ui.patch"
RUNNER = ROOT / "scripts/run-post-chargen-visible-ui-rpcs3-wp1182.ps1"
STAGER = ROOT / "scripts/stage-post-chargen-visible-ui-rpcs3-wp1182.ps1"
RENDERER = ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp"
RENDERER_HEADER = ROOT / "platform/ps3/rsx/RsxRenderDevice.hpp"


class PostChargenVisibleUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")
        cls.stager = STAGER.read_text(encoding="utf-8")
        cls.renderer = RENDERER.read_text(encoding="utf-8")
        cls.renderer_header = RENDERER_HEADER.read_text(encoding="utf-8")

    def test_inventory_route_is_bounded_controller_input(self) -> None:
        for token in (
            "stage=inventory_open_press",
            "stage=inventory_open_release",
            "stage=inventory_close_press",
            "stage=inventory_close_release",
            "SDL_CONTROLLER_BUTTON_B, true",
            "SDL_CONTROLLER_BUTTON_B, false",
            "ordinary_controller_route=1",
            "direct_gui_callback=0",
            "direct_position_write=0",
            "direct_teleport=0",
            "console=0",
        ):
            self.assertIn(token, self.overlay)
        for stage in ("-20", "-21", "-22", "-23", "-24", "-25"):
            self.assertIn(stage, self.overlay)

    def test_readback_paths_are_wp1182_isolated(self) -> None:
        for token in (
            "openmw_ps3_wp1182_post_chargen_visible_ui_readback_ready.txt",
            "openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt",
            "openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm",
            "mPostChargenVisibleUiReadbackRequested",
            "OPENMW_PS3_WP1182_RENDERER_READBACK_CONFIG",
            "OPENMW_PS3_WP1182_RENDERER_READBACK schema=1",
            "isolated_paths=1",
        ):
            self.assertTrue(
                token in self.renderer or token in self.renderer_header,
                token,
            )
        self.assertIn(
            "writePs3PostChargenVisibleUiReadbackReadyMarker(cell)",
            self.overlay,
        )
        self.assertNotIn("= writePs3DoorActivationReadyMarker(cell);", self.overlay)

    def test_host_gate_requires_ordered_capture_and_disables_wp961(self) -> None:
        for token in (
            "WP1182_POST_CHARGEN_VISIBLE_UI_READBACK_READY",
            "WP1182_RENDERER_READBACK schema=1",
            "WP1182_POST_CHARGEN_VISIBLE_UI_COMPLETE",
            "$legacyDoorReadbackInactive",
            "wp1182_legacy_door_readback_inactive",
            "$wp1182Complete.Groups['opened'].Value -eq '1'",
            "$wp1182Complete.Groups['closed'].Value -eq '1'",
            "[int]$capture.Groups['width'].Value -eq 1280",
            "[int]$capture.Groups['height'].Value -eq 720",
            "single_player_start_to_visible_world_gate_complete = $false",
            "physical_ps3_evidence = $false",
        ):
            self.assertIn(token, self.runner)

    def test_stage_preserves_accepted_renderer_baseline(self) -> None:
        for sentinel in (
            "wp800-native-world-readback.enabled",
            "wp894-single-player.enabled",
            "wp954-direct-defaults.enabled",
            "wp957-graphics-quality.enabled",
            "wp968-terrain-base-opaque.enabled",
            "wp970-terrain-blend-native.enabled",
            "wp976-terrain-blend-second-layer.enabled",
            "wp977-terrain-blend-deep-census.enabled",
            "wp1053-osk-container-reservation.enabled",
            "wp1060-bounded-resource-cache.enabled",
            "wp1096-ubo-light-bridge.enabled",
            "wp1097-state-stack-ubo-light-bridge.enabled",
            "wp1098-leaf-ubo-light-binding.enabled",
            "wp1099-per-object-sun-handoff.enabled",
            "wp1134-terrain-blend-third-write-normals.enabled",
        ):
            self.assertIn(sentinel, self.stager)
        self.assertIn("production_renderer_sentinel_count = 15", self.stager)
        self.assertIn("renderer_baseline_preserved = $true", self.stager)

    def test_stage_enables_required_route_sentinels(self) -> None:
        for sentinel in (
            "wp1054-canonical-name-commit.enabled",
            "wp1055-canonical-race-traversal.enabled",
            "wp1059-canonical-race-selection.enabled",
            "wp1061-canonical-class-choice.enabled",
            "wp1181-canonical-chargen-completion.enabled",
            "wp1182-post-chargen-visible-ui.enabled",
        ):
            self.assertIn(sentinel, self.stager)
        self.assertNotIn("'wp961-door-activation.enabled'", self.stager)
        self.assertIn("diagnostic_sentinel_count = $sentinels.Count", self.stager)


if __name__ == "__main__":
    unittest.main()
