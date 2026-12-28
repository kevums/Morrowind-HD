from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp480-native-frame-lifecycle.json"
LIFECYCLE = ROOT / "platform" / "ps3" / "renderer" / "NativeFrameLifecycle.hpp"
DEVICE = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
BOOTSTRAP = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.cpp"
OPENMW_OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp480-native-frame-lifecycle.patch"
SDL_OVERLAY = ROOT / "overlays" / "sdl2-psl1ght-2.31.0" / "wp480-external-rsx-owner.patch"
SDL_BUILDER = ROOT / "scripts" / "build-sdl2-external-rsx-wp480.sh"
RECAST_BUILDER = ROOT / "scripts" / "test-recast-wp360.sh"
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp470.ps1"


class NativeFrameLifecycleEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.lifecycle = LIFECYCLE.read_text(encoding="utf-8")
        cls.device = DEVICE.read_text(encoding="utf-8")
        cls.bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        cls.openmw_overlay = OPENMW_OVERLAY.read_text(encoding="utf-8")
        cls.sdl_overlay = SDL_OVERLAY.read_text(encoding="utf-8")
        cls.sdl_builder = SDL_BUILDER.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_sdl_preserves_services_without_owning_rsx(self) -> None:
        sdl = self.evidence["sdl2_external_rsx"]
        self.assertEqual(sdl["source_version"], "2.31.0")
        self.assertTrue(sdl["video_driver_compiled"])
        self.assertTrue(sdl["joystick_driver_compiled"])
        self.assertTrue(sdl["audio_driver_compiled"])
        self.assertFalse(sdl["hardware_renderer_compiled"])
        self.assertEqual(sdl["forbidden_undefined_symbols"], [])
        self.assertTrue(sdl["rsx_initialization_disabled"])
        self.assertTrue(sdl["video_configuration_disabled"])
        self.assertTrue(sdl["flip_submission_disabled"])
        self.assertIn("OPENMW_PS3_EXTERNAL_RSX", self.sdl_overlay)
        self.assertIn(
            'IMPORTED_LOCATION "${OPENMW_PS3_SDL2_EXTERNAL_RSX_LIBRARY}"',
            self.openmw_overlay,
        )
        self.assertIn("set_target_properties(SDL2::SDL2-static PROPERTIES", self.openmw_overlay)
        for forbidden in (
            "rsxInit",
            "videoConfigure",
            "gcmSetDisplayBuffer",
            "gcmSetFlip",
            "gcmSetFlipMode",
            "gcmSetWaitFlip",
            "gcmGetFlipStatus",
            "gcmResetFlipStatus",
            "rsxFlushBuffer",
        ):
            self.assertIn(forbidden, self.sdl_builder)

    def test_native_device_is_the_single_frame_owner(self) -> None:
        contract = self.evidence["frame_lifecycle_contract"]
        self.assertEqual(contract["presentation_owner"], "RsxRenderDevice")
        self.assertTrue(contract["duplicate_begin_is_idempotent"])
        self.assertTrue(contract["one_swap_submits_one_flip"])
        self.assertFalse(contract["gl_flush_submits_flip"])
        self.assertFalse(contract["marker_write_is_startup_requirement"])
        self.assertEqual(contract["surface"], {
            "width": 1280,
            "height": 720,
            "color_bits": 32,
            "depth_bits": 24,
            "stencil_bits": 8,
            "double_buffered": True,
        })
        self.assertIn("class NativeFrameLifecycle", self.lifecycle)
        self.assertIn("installNativeFrameLifecycle(this)", self.device)
        self.assertIn("mRenderIndex == (renderIndexBefore ^ 1U)", self.device)
        self.assertIn("OPENMW_PS3_NATIVE_FRAME_LIFECYCLE_READY", self.bootstrap)
        self.assertNotIn("&& frameLifecycleInstalled && frameMarker", self.bootstrap)

    def test_openmw_uses_native_traits_without_desktop_gl_context(self) -> None:
        contract = self.evidence["openmw_sdl_osg_bridge"]
        self.assertFalse(contract["sdl_window_requests_opengl"])
        self.assertFalse(contract["desktop_gl_context_created"])
        self.assertTrue(contract["window_size_forced_to_native_surface"])
        self.assertTrue(contract["osg_traits_from_native_surface"])
        self.assertTrue(contract["desktop_gl_realize_operations_skipped"])
        self.assertIn("Uint32 flags = SDL_WINDOW_SHOWN", self.openmw_overlay)
        self.assertIn("mContext = nullptr", self.openmw_overlay)
        self.assertIn("binding.lifecycle->presentFrame()", self.openmw_overlay)
        self.assertIn("binding.lifecycle->beginFrame()", self.openmw_overlay)

    def test_cell_toc_policy_is_reproducible(self) -> None:
        toc = self.evidence["cell_toc_policy"]
        self.assertTrue(toc["openmw_and_selected_dependencies_minimal_toc"])
        self.assertTrue(toc["recast_detour_minimal_toc"])
        self.assertTrue(toc["linker_no_toc_sort"])
        self.assertTrue(toc["automatic_multi_toc_remains_enabled"])
        self.assertIn("-mminimal-toc", RECAST_BUILDER.read_text(encoding="utf-8"))
        self.assertIn("-Wl,--no-toc-sort", self.openmw_overlay)

    def test_exact_packaged_rpcs3_probe_passed_lifecycle_and_readback(self) -> None:
        probe = self.evidence["rpcs3_lifecycle_probe"]
        self.assertEqual(probe["probe_schema"], 11)
        self.assertTrue(probe["probe_completed"])
        self.assertEqual(probe["guest_failures"], 0)
        self.assertEqual(
            probe["exact_eboot"]["sha256"],
            "6eb5310a021391692e031411f43d5478ba094639bb1a5d05bef0ca836b607e0f",
        )
        for key in (
            "passed",
            "binding",
            "lifecycle",
            "frame_begin",
            "duplicate_begin",
            "presented",
            "inactive_present_rejected",
            "one_flip",
            "geometry",
            "texture",
            "valid_draw",
            "image",
        ):
            self.assertTrue(probe["native_ui"][key])

    def test_complete_shell_and_runtime_boundary_are_not_overclaimed(self) -> None:
        shell = self.evidence["game_shell"]
        runtime = self.evidence["rpcs3_game_shell"]
        boundary = self.evidence["runtime_boundary"]
        self.assertTrue(shell["complete_openmw_target_linked"])
        self.assertTrue(shell["external_rsx_sdl_archive_linked"])
        self.assertTrue(runtime["exact_final_self_accepted"])
        self.assertFalse(runtime["native_frame_marker_observed"])
        self.assertTrue(runtime["loader_boundary_observed"])
        self.assertIn("_sysProcessElf", runtime["repeatable_loader_boundary"])
        self.assertFalse(boundary["osg_world_draw_translation_complete"])
        self.assertFalse(boundary["first_live_openmw_frame_presented"])
        self.assertFalse(boundary["physical_console_execution_proved"])
        self.assertIn("NativeFrameLifecycle", self.runner)


if __name__ == "__main__":
    unittest.main()
