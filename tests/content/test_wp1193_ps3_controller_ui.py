import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class Ps3ControllerUiContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT / "overlays/openmw-0.51.0/wp1193-ps3-controller-ui.patch"
        ).read_text(encoding="utf-8")
        cls.apply_script = (
            ROOT / "scripts/apply-openmw-ps3-controller-ui-wp1193.sh"
        ).read_text(encoding="utf-8")
        cls.stage_tool = (
            ROOT / "tools/stage_ps3_controller_ui_hardware_wp1193.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-controller-ui-rpcs3-wp1193.ps1"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/input/wp1193-ps3-controller-ui.json").read_text(
                encoding="utf-8"
            )
        )
        cls.runtime = json.loads(
            (ROOT / "reports/runtime/wp1193-ps3-controller-ui-rpcs3-0004/result.json").read_text(
                encoding="utf-8-sig"
            )
        )
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1193-ps3-controller-ui-hardware-save-safe-v2"
        )

    def test_face_button_images_and_layout_defaults_are_playstation(self) -> None:
        expected = {
            "SDL_CONTROLLER_BUTTON_A": "omw_psx_button_x.dds",
            "SDL_CONTROLLER_BUTTON_B": "omw_psx_button_circle.dds",
            "SDL_CONTROLLER_BUTTON_X": "omw_psx_button_square.dds",
            "SDL_CONTROLLER_BUTTON_Y": "omw_psx_button_triangle.dds",
        }
        for button, texture in expected.items():
            self.assertIn(button, self.patch)
            self.assertIn(texture, self.patch)
        self.assertIn("omw_psx_button_dpad.dds", self.patch)
        layout = (
            self.stage_root
            / "stage/USRDIR/openmw/resources/vfs/mygui/openmw_controllerbuttons.layout"
        ).read_text(encoding="utf-8")
        for texture in (*expected.values(), "omw_psx_button_dpad.dds"):
            self.assertIn(texture, layout)
        for texture in (
            "omw_steam_button_a.dds",
            "omw_steam_button_b.dds",
            "omw_steam_button_x.dds",
            "omw_steam_button_y.dds",
            "omw_steam_button_dpad.dds",
        ):
            self.assertNotIn(texture, layout)

    def test_controller_binding_names_use_ps3_terms(self) -> None:
        for label in (
            "Cross",
            "Circle",
            "Square",
            "Triangle",
            "Select",
            "Start",
            "L1",
            "R1",
            "L2",
            "R2",
            "L3",
            "R3",
        ):
            self.assertIn(f'return "{label}";', self.patch)
        self.assertIn("bindings_unchanged=1", self.patch)

    def test_pregame_prompt_is_not_xbox_named(self) -> None:
        source = (ROOT / "platform/ps3/input/PreGamePageRenderer.cpp").read_text(
            encoding="utf-8"
        )
        self.assertIn('"D-PAD MOVE  CROSS SELECT"', source)
        self.assertNotIn('"D-PAD NAVIGATE  X SELECT"', source)

    def test_overlay_is_idempotent_and_stage_transform_is_exact(self) -> None:
        self.assertIn("apply --recount --reverse --check", self.apply_script)
        self.assertIn("apply --recount --check", self.apply_script)
        self.assertIn("PS3_LAYOUT_REPLACEMENTS", self.stage_tool)
        self.assertIn("layout_text.count(xbox_path) != 1", self.stage_tool)
        self.assertIn("Xbox-style face or D-pad fallback remains", self.stage_tool)

    def test_runtime_resolved_ps3_ui_and_reached_engine_loop(self) -> None:
        self.assertIn("OPENMW_PS3_WP1193_CONTROLLER_UI", self.runner)
        self.assertTrue(self.runtime["ps3_controller_ui_marker_observed"])
        self.assertTrue(self.runtime["ps3_face_icons_resolved"])
        self.assertTrue(self.runtime["playstation_layout_paths_present"])
        self.assertTrue(self.runtime["xbox_facing_layout_fallback_absent"])
        self.assertTrue(self.runtime["runtime_boundary_passed"])
        self.assertTrue(self.runtime["required_content_loaded"])
        self.assertTrue(self.runtime["engine_loop_observed"])
        self.assertEqual(self.runtime["fatal_lines"], 0)
        self.assertTrue(self.runtime["passed"])
        self.assertFalse(self.runtime["physical_ps3_evidence"])

    def test_hardware_update_is_exact_and_save_safe(self) -> None:
        package = self.report["hardware_package"]
        path = ROOT / package["path"]
        self.assertTrue(path.is_file())
        self.assertEqual(path.stat().st_size, package["bytes"])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), package["sha256"])
        self.assertEqual(package["title_id"], "OMWP00010")
        self.assertEqual(package["version"], "02.07")
        self.assertTrue(package["existing_save_files_preserved"])
        self.assertFalse(package["bethesda_game_data_included"])

    def test_wp1192_rsx_interpretation_is_corrected(self) -> None:
        prior = json.loads(
            (ROOT / "reports/renderer/wp1192-shared-water-frames.json").read_text(
                encoding="utf-8"
            )
        )
        interpretation = prior["native_resource_interpretation"]
        self.assertEqual(interpretation["cache_key"], "osg::Image identity")
        self.assertTrue(interpretation["world_local_images_were_already_deduplicated"])
        self.assertFalse(interpretation["duplicate_rsx_image_savings_claimed"])


if __name__ == "__main__":
    unittest.main()
