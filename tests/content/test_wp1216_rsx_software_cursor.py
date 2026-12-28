import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class RsxSoftwareCursorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bridge_header = (ROOT / "platform/ps3/osg/OsgMyGuiBridge.hpp").read_text()
        cls.bridge = (ROOT / "platform/ps3/osg/OsgMyGuiBridge.cpp").read_text()
        cls.cursor_state = (ROOT / "platform/ps3/renderer/NativeUiCursorState.hpp").read_text()
        cls.packet = (ROOT / "platform/ps3/renderer/NativeWorldBackend.hpp").read_text()
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text()
        cls.overlay = (ROOT / "overlays/openmw-0.51.0/wp1216-ps3-rsx-software-cursor.patch").read_text()
        cls.report = json.loads((ROOT / "reports/renderer/wp1214-software-cursor-geometry-reuse.json").read_text())
        cls.wp1216_report = json.loads(
            (ROOT / "reports/renderer/wp1216-rsx-software-cursor.json").read_text()
        )

    def test_wp1214_physical_failure_is_recorded(self):
        self.assertEqual(
            self.report["status"],
            "physical_cursor_failed_geometry_optimization_remains_valid",
        )
        self.assertFalse(self.report["cursor_fix"]["physical_result"]["software_cursor_visible"])
        self.assertFalse(self.report["rpcs3_proof"]["cursor_path_passed"])

    def test_logical_visibility_is_separate_from_mygui_pointer_widget(self):
        self.assertIn("publishNativeUiCursorState", self.cursor_state)
        self.assertIn("state.visible = visible", self.cursor_state)
        self.assertIn("state.active = active", self.cursor_state)
        self.assertIn("MyGUI::PointerManager::getInstance().setVisible(false)", self.overlay)
        self.assertGreaterEqual(self.overlay.count("publishNativeUiCursorState"), 3)

    def test_cursor_is_an_explicit_fixed_ui_packet(self):
        self.assertIn("submitSoftwareCursor", self.bridge_header)
        self.assertIn("makeCursorPixels", self.bridge)
        self.assertIn("std::array<Renderer::NativeWorldVertex, 6>", self.bridge)
        self.assertIn("NativeResourceClass::FixedUi", self.bridge)
        self.assertIn("packet.softwareCursor = true", self.bridge)
        self.assertIn("mNativeUiBridge.submitSoftwareCursor(viewport)", self.overlay)

    def test_cursor_is_gated_and_reuses_stationary_geometry(self):
        self.assertIn("!cursorState.visible || !cursorState.active", self.bridge)
        self.assertIn("x == mCursorX && y == mCursorY", self.bridge)
        self.assertIn("mStats.cursorGeometryUploads", self.bridge)
        self.assertIn("mStats.cursorPacketsSubmitted", self.bridge)

    def test_backend_proves_actual_rsx_draw_and_stereo_mrt(self):
        self.assertIn("bool softwareCursor = false", self.packet)
        self.assertIn("if (packet.softwareCursor)", self.backend)
        self.assertIn("OPENMW_PS3_SOFTWARE_CURSOR_DRAW schema=2", self.backend)
        self.assertIn("stage=rsx_draw", self.backend)
        self.assertIn("stereo_mrt=%u", self.backend)
        self.assertIn("reported[reportIndex]", self.backend)

    def test_cursor_resources_do_not_reduce_world_residency(self):
        backend_header = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.hpp").read_text()
        self.assertIn("MaxGeometryResources = 577", backend_header)
        self.assertIn("MaxTextureResources = 257", backend_header)
        self.assertIn("ReservedUiGeometryResources = 129", backend_header)
        self.assertIn("ReservedUiTextureResources = 130", backend_header)

    def test_enable_marker_no_longer_claims_mygui_pixels(self):
        self.assertIn("OPENMW_PS3_SOFTWARE_CURSOR schema=2", self.overlay)
        self.assertIn("renderer=rsx_fixed_ui", self.overlay)
        added_lines = "\n".join(
            line[1:] for line in self.overlay.splitlines() if line.startswith("+")
        )
        self.assertNotIn("OPENMW_PS3_SOFTWARE_CURSOR schema=1", added_lines)

    def test_hardware_package_is_save_safe_and_physical_claim_is_pending(self):
        package = self.wp1216_report["hardware_package"]
        self.assertEqual(package["version"], "02.26")
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        self.assertTrue(package["frame_packed_request_retained"])
        self.assertIn("pending", self.wp1216_report["physical_acceptance"]["status"])

    def test_rpcs3_gate_requires_actual_stereo_cursor_draw(self):
        proof = self.wp1216_report["rpcs3_proof"]
        self.assertEqual(proof["enable_markers"], 1)
        self.assertEqual(proof["bridge_submit_markers"], 1)
        self.assertEqual(proof["rsx_draw_markers"], 1)
        self.assertEqual(proof["stereo_mrt_draw_markers"], 1)
        self.assertFalse(proof["physical_visibility_claimed"])


if __name__ == "__main__":
    unittest.main()
