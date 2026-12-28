import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class Wp1279CumulativeLoadHardwareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1279-cumulative-load-hardware.json").read_text()
        )
        cls.param = (
            ROOT / "config/param-openmw-wp1279-cumulative-load-hardware.xml"
        ).read_text()
        cls.stager = (
            ROOT / "tools/stage_cumulative_load_checkpoint_wp1279.py"
        ).read_text()
        cls.packager = (
            ROOT / "scripts/package-cumulative-load-checkpoint-wp1279.sh"
        ).read_text()

    def test_checkpoint_uses_the_user_confirmed_wp1251_isolation_base(self):
        trigger = self.report["trigger"]
        self.assertEqual(trigger["user_report"], "cursor works")
        self.assertTrue(trigger["wp1251_cursor_visible_user_confirmed"])
        self.assertTrue(trigger["wp1251_freeze_isolation_checkpoint_cleared"])
        self.assertIn("wp1251-hardware-freeze-isolation-save-safe", self.stager)

    def test_exact_diagnostics_stripped_wp1277_identity_is_locked(self):
        source = self.report["production_source"]
        self.assertEqual(
            source["raw_elf_sha256"],
            "2dce40667b08a94bcc265f5eacb85f848bcf397cc67bab228dd0609698d9102d",
        )
        self.assertEqual(
            source["eboot_sha256"],
            "798651f54104c1b2df687f3c186aa67a7da18c81409e33b819d4f58f8ee63871",
        )
        self.assertTrue(source["diagnostics_stripped"])
        self.assertIn(source["raw_elf_sha256"], self.stager)
        self.assertIn(source["eboot_sha256"], self.stager)
        self.assertIn(source["eboot_sha256"], self.packager)

    def test_version_advances_over_wp1251(self):
        package = self.report["hardware_package"]
        self.assertEqual(package["version"], "02.29")
        self.assertEqual(package["title_id"], "OMWP00010")
        self.assertEqual(
            package["content_id"], "UP0001-OMWP00010_00-0000000000000000"
        )
        self.assertIn('<value name="APP_VER" type="string">02.29</value>', self.param)
        self.assertIn('<value name="VERSION" type="string">02.29</value>', self.param)

    def test_package_is_verified_save_safe_and_owner_content_free(self):
        package = self.report["hardware_package"]
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        self.assertTrue(package["requires_existing_owner_content"])
        self.assertEqual(package["files"], 406)
        self.assertEqual(package["directories"], 63)
        self.assertEqual(package["items"], 469)

    def test_cursor_frame_packed_water_and_distant_features_are_retained(self):
        retained = self.report["retained"]
        for key in (
            "rsx_software_cursor",
            "frame_packed_request",
            "stereo_ui_mrt",
            "display_settings_ui",
            "stereo_depth_scaler",
            "playstation_controller_ui",
            "distant_terrain",
            "object_paging",
            "water_culling",
            "existing_saves",
        ):
            self.assertTrue(retained[key])

    def test_stage_and_package_forbid_diagnostics_saves_and_game_data(self):
        source = self.stager + self.packager
        for suffix in (
            ".omwsave",
            ".esm",
            ".esp",
            ".omwaddon",
            ".omwgame",
            ".bsa",
            ".ba2",
        ):
            self.assertIn(suffix, source)
        self.assertIn("wp1204-frame-packed-hardware-request.enabled", source)
        self.assertIn("wp1211-world-phase-timing.enabled", source)
        self.assertIn("diagnostics_stripped", self.stager)

    def test_physical_performance_and_promotion_remain_pending(self):
        focus = self.report["physical_test_focus"]
        self.assertIn("black-screen/freeze", focus["primary"])
        self.assertIn("frame-packed", focus["frame_packed"])
        self.assertIn("land, water, and all distant objects", focus["loading"])
        self.assertFalse(focus["physical_runtime_passed"])
        self.assertFalse(focus["rolling_baseline_promoted"])


if __name__ == "__main__":
    unittest.main()
