import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class CurrentProductionHardwareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1248-current-production-hardware.json").read_text()
        )
        cls.param = (
            ROOT / "config/param-openmw-wp1248-current-production-hardware.xml"
        ).read_text()
        cls.builder = (
            ROOT / "scripts/build-openmw-current-production-hardware-wp1248.sh"
        ).read_text()
        cls.nativepack = (
            ROOT / "scripts/package-openmw-current-production-hardware-nativepack-wp1248.sh"
        ).read_text()
        cls.packager = (
            ROOT / "scripts/package-current-production-hardware-wp1248.sh"
        ).read_text()
        cls.stager = (
            ROOT / "tools/stage_current_production_hardware_wp1248.py"
        ).read_text()

    def test_cursor_hardware_gate_is_scoped_to_user_report(self):
        gate = self.report["cursor_gate"]
        self.assertEqual(gate["user_report"], "cursor works")
        self.assertTrue(gate["physical_cursor_gate_passed"])
        self.assertTrue(gate["stereo_fusion_recheck_pending"])
        self.assertTrue(gate["gameplay_hiding_recheck_pending"])

    def test_hardware_freeze_rejects_wp1248_as_rolling_baseline(self):
        self.assertEqual(
            self.report["status"],
            "physical_hardware_failed_black_screen_console_freeze",
        )
        gate = self.report["physical_runtime_gate"]
        self.assertEqual(gate["user_report"], "1248 black screen/console freeze")
        self.assertTrue(gate["package_booted_far_enough_to_render_cursor"])
        self.assertTrue(gate["black_screen_observed"])
        self.assertTrue(gate["console_freeze_observed"])
        self.assertFalse(gate["runtime_stability_passed"])
        self.assertFalse(gate["frame_packed_and_performance_gate_passed"])
        self.assertIn("do not use WP1248", gate["disposition"])

    def test_release_uses_exact_recorded_clean_production_identity(self):
        build = self.report["native_build"]
        self.assertEqual(
            build["raw_elf_sha256"],
            "576493bd985c813d7f157f00f182d1eb640f83095feb3e425fc7486269fc2099",
        )
        self.assertTrue(
            self.report["production_baseline"][
                "raw_elf_matches_recorded_wp1239_clean_production"
            ]
        )
        self.assertEqual(build["inline_savres_branches"], 0)
        self.assertTrue(build["linked_import_table_passed"])

    def test_version_and_install_identity_advance_existing_title(self):
        package = self.report["hardware_package"]
        self.assertEqual(package["version"], "02.27")
        self.assertEqual(package["title_id"], "OMWP00010")
        self.assertEqual(
            package["content_id"], "UP0001-OMWP00010_00-0000000000000000"
        )
        self.assertIn('<value name="APP_VER" type="string">02.27</value>', self.param)
        self.assertIn('<value name="VERSION" type="string">02.27</value>', self.param)

    def test_hardware_package_is_verified_and_save_safe(self):
        package = self.report["hardware_package"]
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        self.assertTrue(package["requires_existing_owner_content"])
        self.assertEqual(package["files"], 406)
        self.assertEqual(package["items"], 469)

    def test_cursor_stereo_and_depth_controls_are_retained(self):
        package = self.report["hardware_package"]
        self.assertTrue(package["software_cursor_retained"])
        self.assertTrue(package["frame_packed_request_retained"])
        self.assertTrue(package["display_settings_and_depth_scaler_retained"])
        self.assertTrue(package["stereo_ui_mrt_retained"])

    def test_builder_and_signer_reject_temporary_diagnostics(self):
        for marker in (
            "OPENMW_PS3_WP1183",
            "OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE",
            "prebuffer_bytes=",
            "record_index_route=",
            "bound_texture_profile=",
            "lazy_composite=",
            "composite_updaters=",
            "OPENMW_PS3_WP1238_TEXTURE_PROPERTY_PHASE",
        ):
            self.assertIn(marker, self.builder)
            self.assertIn(marker, self.nativepack)

    def test_stage_and_package_block_owner_data_and_save_fixtures(self):
        for suffix in (".omwsave", ".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"):
            self.assertIn(suffix, self.stager + self.packager)
        self.assertIn("wp1211-world-phase-timing.enabled", self.packager)
        self.assertIn("wp1204-frame-packed-hardware-request.enabled", self.packager)

    def test_next_physical_focus_is_not_claimed_as_proven(self):
        focus = self.report["physical_test_focus"]
        self.assertIn("black-screen", focus["primary"])
        self.assertIn("WP1216", focus["primary"])
        self.assertIn("distant-object", focus["secondary"])
        self.assertFalse(focus["physical_performance_claimed"])


if __name__ == "__main__":
    unittest.main()
