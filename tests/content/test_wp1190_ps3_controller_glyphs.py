import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Ps3ControllerGlyphContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (ROOT / "overlays/openmw-0.51.0/wp1190-ps3-controller-glyphs.patch").read_text()
        cls.apply_script = (ROOT / "scripts/apply-openmw-ps3-controller-glyphs-wp1190.sh").read_text()
        cls.controller = (ROOT / "upstream/openmw/apps/openmw/mwinput/controllermanager.cpp").read_text()
        cls.texture_root = ROOT / "upstream/openmw/files/data/textures"
        cls.runner = (ROOT / "scripts/run-ps3-controller-glyphs-rpcs3-wp1190.ps1").read_text()
        cls.stager = (ROOT / "tools/stage_ps3_controller_glyphs_hardware_wp1190.py").read_text()
        cls.packager = (ROOT / "scripts/package-ps3-controller-glyphs-hardware-wp1190.sh").read_text()
        cls.report = json.loads(
            (ROOT / "reports/input/wp1190-ps3-controller-glyphs.json").read_text()
        )

    def test_ps3_build_forces_playstation_presentation_type(self) -> None:
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertIn("return SDL_CONTROLLER_TYPE_PS3;", self.patch)
        self.assertIn("bindings_unchanged=1", self.patch)

    def test_upstream_routes_face_buttons_to_psx_textures(self) -> None:
        expected = {
            "SDL_CONTROLLER_BUTTON_A": "omw_psx_button_x.dds",
            "SDL_CONTROLLER_BUTTON_B": "omw_psx_button_circle.dds",
            "SDL_CONTROLLER_BUTTON_X": "omw_psx_button_square.dds",
            "SDL_CONTROLLER_BUTTON_Y": "omw_psx_button_triangle.dds",
        }
        for button, texture in expected.items():
            self.assertIn(button, self.controller)
            self.assertIn(texture, self.controller)
            self.assertTrue((self.texture_root / texture).is_file())

    def test_ps3_dpad_and_labeled_shoulder_trigger_assets_exist(self) -> None:
        for texture in (
            "omw_psx_button_dpad.dds",
            "omw_steam_button_l1.dds",
            "omw_steam_button_r1.dds",
            "omw_steam_button_l2.dds",
            "omw_steam_button_r2.dds",
            "omw_steam_button_l3.dds",
            "omw_steam_button_r3.dds",
        ):
            self.assertTrue((self.texture_root / texture).is_file())

    def test_overlay_is_idempotent(self) -> None:
        self.assertIn("apply --reverse --check", self.apply_script)
        self.assertIn("git -C \"${source_root}\" apply --check", self.apply_script)
        self.assertIn("OPENMW_PS3_WP1190_CONTROLLER_GLYPHS", self.apply_script)

    def test_runtime_gate_is_glyph_specific_and_cold_cache_safe(self) -> None:
        self.assertIn("[string] $PpuDecoder = 'Interpreter (static)'", self.runner)
        self.assertIn("ProcessStartInfo", self.runner)
        self.assertIn("OPENMW_PS3_WP1190_CONTROLLER_GLYPHS", self.runner)
        self.assertIn("runtimeBoundaryPassed", self.runner)
        self.assertIn("required_content_loaded", self.runner)
        self.assertIn("engine_loop_observed", self.runner)

    def test_accepted_runtime_reached_ui_and_engine_boundaries(self) -> None:
        runtime = self.report["runtime"]
        self.assertTrue(runtime["glyph_marker_observed"])
        self.assertTrue(runtime["renderer_handoff_observed"])
        self.assertTrue(runtime["engine_entry_observed"])
        self.assertTrue(runtime["morrowind_esm_loaded"])
        self.assertTrue(runtime["engine_loop_observed"])
        self.assertFalse(runtime["timed_out"])
        self.assertEqual(runtime["fatal"], 0)
        self.assertTrue(runtime["passed"])

    def test_save_safe_hardware_stage_is_pinned(self) -> None:
        self.assertIn("wp1188-water-distant-hardware-save-safe", self.stager)
        self.assertIn("controller_menus_enabled", self.stager)
        self.assertIn('"bethesda_game_data_included": False', self.stager)
        self.assertIn("8ecf05b9f356219e416c7cc2184398b8c87d046b4f67273879aa048931809b46", self.packager)
        self.assertIn("wp1190-ps3-controller-glyphs.enabled", self.packager)

    def test_hardware_update_is_exact_and_preserves_owner_files(self) -> None:
        package = self.report["hardware_package"]
        path = ROOT / package["path"]
        self.assertTrue(path.is_file())
        self.assertEqual(path.stat().st_size, package["bytes"])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), package["sha256"])
        self.assertEqual(package["title_id"], "OMWP00010")
        self.assertEqual(package["version"], "02.04")
        self.assertTrue(package["existing_save_files_preserved"])
        self.assertFalse(package["bethesda_game_data_included"])


if __name__ == "__main__":
    unittest.main()
