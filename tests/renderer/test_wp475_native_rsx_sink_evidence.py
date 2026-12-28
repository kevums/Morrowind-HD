from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "reports" / "dependencies" / "wp475-native-rsx-command-sink.json"
SINK = ROOT / "platform" / "ps3" / "rsx" / "LegacyGlRsxCommandSink.cpp"
BOOTSTRAP = ROOT / "platform" / "ps3" / "renderer" / "GameShellBootstrap.cpp"
BOUNDARY = ROOT / "platform" / "ps3" / "renderer" / "LegacyGlRsxBoundary.cpp"
CMAKE = ROOT / "platform" / "ps3" / "rsx" / "CMakeLists.txt"
OVERLAY = ROOT / "overlays" / "openmw-0.51.0" / "wp475-native-rsx-command-sink.patch"
RUNNER = ROOT / "scripts" / "run-game-shell-rpcs3-wp470.ps1"
OSG_SCRIPT = ROOT / "scripts" / "test-osg-wp420.sh"


class NativeRsxCommandSinkEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.sink = SINK.read_text(encoding="utf-8")
        cls.bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        cls.boundary = BOUNDARY.read_text(encoding="utf-8")
        cls.cmake = CMAKE.read_text(encoding="utf-8")
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8")

    def test_same_native_runtime_is_linked_into_probe_and_game_shell(self) -> None:
        runtime = self.evidence["native_rsx_runtime"]
        shell = self.evidence["game_shell"]
        self.assertEqual(self.evidence["work_package"], "WP-475")
        self.assertTrue(runtime["same_archive_used_by_probe_and_game_shell"])
        self.assertTrue(runtime["deterministic_archive_headers"])
        self.assertTrue(runtime["linked_output_hash_stable_after_forced_archive_rebuild"])
        self.assertEqual(runtime["archive"]["bytes"], 788098)
        self.assertIn("<CMAKE_AR> qcD", self.cmake)
        self.assertIn("<CMAKE_RANLIB> -D", self.cmake)
        self.assertTrue(shell["complete_openmw_target_linked"])
        self.assertIn("add_library(openmw_ps3_rsx_runtime STATIC", self.cmake)
        self.assertIn("OPENMW_PS3_RSX_RUNTIME_LIBRARY", self.overlay)
        self.assertIn("OPENMW_PS3_NATIVE_RSX_SINK=1", self.overlay)

    def test_bootstrap_installs_sink_before_openmw_configuration(self) -> None:
        shell = self.evidence["game_shell"]
        self.assertTrue(shell["native_device_initialized_before_openmw_configuration"])
        self.assertTrue(shell["native_sink_installed_before_openmw_configuration"])
        self.assertEqual(
            shell["native_sink_marker_path"],
            "/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt",
        )
        self.assertIn("runtime.device.initialize()", self.bootstrap)
        self.assertIn("runtime.sink.install()", self.bootstrap)
        self.assertIn("OPENMW_PS3_NATIVE_RSX_SINK_READY", self.bootstrap)
        self.assertIn("presentation=separate", self.bootstrap)

    def test_translation_is_bounded_and_presentation_stays_separate(self) -> None:
        contract = self.evidence["legacy_gl_sink_contract"]
        self.assertEqual(contract["coordinate_conversion"], "bottom-left to top-left")
        self.assertEqual(contract["clear_color_format"], "A8R8G8B8")
        self.assertEqual(contract["clear_depth_stencil_format"], "Z24S8")
        self.assertFalse(contract["flush_submits_flip"])
        self.assertFalse(contract["finish_submits_flip"])
        self.assertTrue(contract["unlowered_draw_and_resource_commands_fail_closed"])
        self.assertIn("rsxFlushBuffer", self.sink)
        self.assertIn("mDevice.waitForIdle()", self.sink)
        self.assertIn("native_draw_packet_required", self.boundary)
        self.assertIn("GL_INVALID_OPERATION", self.boundary)

    def test_exact_packaged_rpc3_probe_passed_readback(self) -> None:
        probe = self.evidence["rpcs3_sink_probe"]
        self.assertEqual(probe["probe_schema"], 10)
        self.assertTrue(probe["probe_completed"])
        self.assertEqual(probe["guest_failures"], 0)
        for key in (
            "passed",
            "installed",
            "coordinates",
            "packing",
            "readback",
            "invalid_rejected",
            "no_flip",
        ):
            self.assertTrue(probe["legacy_gl_sink"][key])
        self.assertEqual(probe["legacy_gl_sink"]["sink_rejected"], 2)
        self.assertEqual(probe["legacy_gl_sink"]["boundary_rejected"], 0)
        self.assertEqual(probe["legacy_gl_sink"]["background_pixel"], "0xff102030")
        self.assertEqual(probe["legacy_gl_sink"]["scissor_pixel"], "0xff4080c0")

    def test_cell_toc_and_exact_self_gates_are_not_overclaimed(self) -> None:
        toc = self.evidence["cell_toc_policy"]
        runtime = self.evidence["rpcs3_game_shell"]
        boundary = self.evidence["runtime_boundary"]
        self.assertTrue(toc["all_selected_osg_ppu_libraries_and_plugins_minimal_toc"])
        self.assertIn("-mminimal-toc", OSG_SCRIPT.read_text(encoding="utf-8"))
        self.assertTrue(runtime["exact_final_self_accepted"])
        self.assertFalse(runtime["native_sink_marker_observed"])
        self.assertTrue(runtime["loader_boundary_observed"])
        self.assertIn("_sysProcessElf", runtime["repeatable_loader_boundary"])
        self.assertEqual(runtime["fatal_lines"], 0)
        self.assertTrue(runtime["config_unchanged"])
        self.assertFalse(boundary["osg_draw_translation_complete"])
        self.assertFalse(boundary["first_live_openmw_frame_presented"])
        self.assertIn("NativeRsxSink", self.runner)
        self.assertIn("loader_boundary_observed", self.runner)


if __name__ == "__main__":
    unittest.main()
