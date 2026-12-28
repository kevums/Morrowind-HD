import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class HardwareFreezeIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1251-hardware-freeze-isolation.json").read_text()
        )
        cls.param = (
            ROOT / "config/param-openmw-wp1251-hardware-freeze-isolation.xml"
        ).read_text()
        cls.stager = (
            ROOT / "tools/stage_hardware_freeze_isolation_wp1251.py"
        ).read_text()
        cls.packager = (
            ROOT / "scripts/package-hardware-freeze-isolation-wp1251.sh"
        ).read_text()

    def test_trigger_records_wp1248_physical_failure_without_losing_cursor_result(self):
        trigger = self.report["trigger"]
        self.assertEqual(trigger["user_report"], "1248 black screen/console freeze")
        self.assertTrue(trigger["cursor_rendered_before_failure"])
        self.assertFalse(trigger["wp1248_runtime_stability_passed"])

    def test_isolation_uses_exact_wp1216_cursor_image(self):
        baseline = self.report["isolation_baseline"]
        self.assertEqual(
            baseline["exact_wp1216_eboot_sha256"],
            "fca7fbf5ad81849658383bc303656d20cbe232f548af773bb856b1144cc5cb29",
        )
        self.assertIn(baseline["exact_wp1216_eboot_sha256"], self.stager)
        self.assertIn(baseline["exact_wp1216_eboot_sha256"], self.packager)
        self.assertFalse(baseline["engine_or_renderer_code_changes"])
        self.assertFalse(baseline["settings_changes"])
        self.assertFalse(baseline["save_format_changes"])

    def test_update_advances_version_over_failed_wp1248(self):
        package = self.report["hardware_package"]
        self.assertEqual(package["version"], "02.28")
        self.assertEqual(package["title_id"], "OMWP00010")
        self.assertEqual(
            package["content_id"], "UP0001-OMWP00010_00-0000000000000000"
        )
        self.assertIn('<value name="APP_VER" type="string">02.28</value>', self.param)
        self.assertIn('<value name="VERSION" type="string">02.28</value>', self.param)

    def test_package_is_inventory_verified_and_save_safe(self):
        package = self.report["hardware_package"]
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        self.assertTrue(package["requires_existing_owner_content"])
        self.assertEqual(package["files"], 406)
        self.assertEqual(package["directories"], 63)
        self.assertEqual(package["items"], 469)

    def test_test_keeps_cursor_stereo_ui_and_world_features(self):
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

    def test_post_wp1216_loading_change_set_is_excluded(self):
        excluded = "\n".join(self.report["post_wp1216_changes_excluded"])
        for work_package in ("WP1221", "WP1223", "WP1230", "WP1231", "WP1239"):
            self.assertIn(work_package, excluded)

    def test_result_is_a_bisection_gate_not_a_performance_claim(self):
        interpretation = self.report["physical_interpretation"]
        self.assertIn("post-WP1216", interpretation["if_wp1251_passes_same_transition"])
        self.assertIn("cursor", interpretation["if_wp1251_freezes_same_way"])
        self.assertFalse(interpretation["performance_claimed"])
        self.assertFalse(interpretation["rolling_baseline_promoted"])

    def test_physical_result_rejects_wp1251_and_selects_video_path_split(self):
        self.assertEqual(
            self.report["status"],
            "physical_hardware_rejected_black_screen_console_freeze",
        )
        result = self.report["physical_hardware_result"]
        self.assertTrue(result["tested"])
        self.assertEqual(result["user_report"], "1251 black screen/console freeze")
        self.assertFalse(result["runtime_stability_passed"])
        self.assertTrue(result["black_screen_observed"])
        self.assertTrue(result["console_freeze_observed"])
        self.assertEqual(result["cursor_visibility"], "not_reported")
        self.assertFalse(result["package_accepted_as_baseline"])
        self.assertIn("1080p side-by-side", self.report["physical_interpretation"]["next_split"])

    def test_stage_and_package_reject_saves_and_game_data(self):
        source = self.stager + self.packager
        for suffix in (".omwsave", ".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"):
            self.assertIn(suffix, source)
        self.assertIn("wp1204-frame-packed-hardware-request.enabled", source)
        self.assertIn("wp1211-world-phase-timing.enabled", source)


if __name__ == "__main__":
    unittest.main()
