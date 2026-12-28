from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp485-native-world-bridge.json"
BRIDGE = ROOT / "platform" / "ps3" / "osg" / "OsgNativeWorldBridge.cpp"
RESOURCE_SINK = ROOT / "platform" / "ps3" / "osg" / "OsgNativeResourceSink.cpp"
BINDING = ROOT / "platform" / "ps3" / "renderer" / "NativeWorldBackendBinding.hpp"
BACKEND = ROOT / "platform" / "ps3" / "rsx" / "RsxNativeWorldBackend.cpp"
DEVICE = ROOT / "platform" / "ps3" / "rsx" / "RsxRenderDevice.cpp"
PROBE = ROOT / "platform" / "ps3" / "rsx" / "probe_main.cpp"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp485-native-world-bridge.patch"
MYGUI_BUILDER = ROOT / "scripts" / "test-mygui-wp440.sh"
LUA_BUILDER = ROOT / "scripts" / "test-lua-wp450.sh"
ICU_BUILDER = ROOT / "scripts" / "test-icu-wp405.sh"


class NativeWorldBridgeEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.bridge = BRIDGE.read_text(encoding="utf-8")
        cls.resource_sink = RESOURCE_SINK.read_text(encoding="utf-8")
        cls.binding = BINDING.read_text(encoding="utf-8")
        cls.backend = BACKEND.read_text(encoding="utf-8")
        cls.device = DEVICE.read_text(encoding="utf-8")
        cls.probe = PROBE.read_text(encoding="utf-8")
        cls.overlay = OVERLAY.read_text(encoding="utf-8")

    def test_scene_root_installs_a_bounded_native_bridge(self) -> None:
        contract = self.evidence["native_world_bridge"]
        self.assertEqual(self.evidence["work_package"], "WP-485")
        self.assertTrue(contract["installed_during_rendering_manager_construction"])
        self.assertTrue(contract["installation_is_startup_requirement"])
        self.assertEqual(contract["geometry_budget_bytes"], 64 * 1024 * 1024)
        self.assertEqual(contract["texture_budget_bytes"], 64 * 1024 * 1024)
        self.assertTrue(contract["pinned_corpus_compatibility_source_mode"])
        self.assertIn("installNativeWorldBridge(*sceneRoot)", self.overlay)
        self.assertIn("shutdownNativeWorldBridge()", self.overlay)
        self.assertIn("addRenderBinPrototype", self.bridge)
        self.assertIn("extractRenderBin", self.bridge)
        self.assertIn("64U * 1024U * 1024U", self.bridge)
        self.assertIn("ShaderSourceMode::CapturedCompatibility", self.bridge)

    def test_backend_binding_and_frame_state_fail_closed(self) -> None:
        handoff = self.evidence["frame_state_handoff"]
        self.assertTrue(handoff["extracted_before_world_resource_lowering"])
        self.assertTrue(handoff["changed_state_rejected_after_constant_use"])
        self.assertIn("installNativeWorldBackend(&mNativeWorld", self.device)
        self.assertIn("updateWorldFrameState(draw.frameState)", self.resource_sink)
        self.assertIn("mHaveConstantState || mWorldFragmentVariantCount != 0", self.backend)
        self.assertIn("generation", self.binding)
        self.assertIn("frame_state=%u late_state_rejected=%u", self.probe)

    def test_wp485_shadow_boundary_remains_recorded_after_later_advances(self) -> None:
        contract = self.evidence["native_world_bridge"]
        boundary = self.evidence["runtime_boundary"]
        self.assertFalse(contract["production_shadow_frame_texture_resolution"])
        self.assertTrue(contract["shadow_bindings_bypassed_until_live_cascade_handoff"])
        self.assertFalse(boundary["production_shadow_sampling_enabled"])
        self.assertIn("frameTextureBypasses", self.resource_sink)
        self.assertIn("NativeWorldFrameGraph", self.bridge)
        self.assertIn("}, true);", self.bridge)
        self.assertIn("state, true)", self.device)

    def test_dependency_toc_refreshes_are_reproducible(self) -> None:
        toc = self.evidence["cell_toc_policy"]
        self.assertTrue(toc["linker_no_toc_sort"])
        self.assertTrue(toc["automatic_multi_toc_remains_enabled"])
        for builder in (MYGUI_BUILDER, LUA_BUILDER, ICU_BUILDER):
            self.assertIn("-mminimal-toc", builder.read_text(encoding="utf-8"))
        self.assertIn("platform/common/hash/Sha256.cpp", self.overlay)

    def test_exact_packaged_probe_passed_new_and_prior_rsx_gates(self) -> None:
        probe = self.evidence["rpcs3_native_world_probe"]
        self.assertEqual(probe["probe_schema"], 11)
        self.assertTrue(probe["probe_completed"])
        self.assertEqual(probe["guest_failures"], 0)
        self.assertEqual(
            probe["exact_eboot"]["sha256"],
            "5fb23cce292f73534dab4526e59af93ba253c9799741664b0b6615462afce18a",
        )
        world = probe["native_world"]
        for key in (
            "passed",
            "frame_state_updated",
            "late_frame_state_rejected",
            "valid_draw_submitted",
            "invalid_draw_rejected",
            "stale_handle_rejected",
            "gpu_readback_passed",
        ):
            self.assertTrue(world[key])
        self.assertTrue(probe["native_ui_passed"])
        self.assertTrue(probe["shadow_cascade_probe_passed"])

    def test_complete_shell_boundary_is_not_overclaimed(self) -> None:
        shell = self.evidence["game_shell"]
        runtime = self.evidence["rpcs3_game_shell"]
        boundary = self.evidence["runtime_boundary"]
        self.assertTrue(shell["complete_openmw_target_linked"])
        self.assertTrue(shell["production_world_bridge_linked"])
        self.assertTrue(runtime["exact_final_self_accepted"])
        self.assertTrue(runtime["loader_boundary_observed"])
        self.assertFalse(runtime["native_frame_marker_observed"])
        self.assertEqual(runtime["fatal_lines"], 0)
        self.assertIn("_sysProcessElf", runtime["repeatable_loader_boundary"])
        self.assertFalse(boundary["live_openmw_world_draw_observed"])
        self.assertFalse(boundary["first_live_openmw_frame_presented"])
        self.assertFalse(boundary["physical_console_execution_proved"])


if __name__ == "__main__":
    unittest.main()
