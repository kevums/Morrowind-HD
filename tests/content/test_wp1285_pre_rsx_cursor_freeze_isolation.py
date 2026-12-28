import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (
        ROOT
        / "reports/renderer/wp1285-pre-rsx-cursor-freeze-isolation.json"
    ).read_text(encoding="utf-8")
)
PARAM = (
    ROOT / "config/param-openmw-wp1285-pre-rsx-cursor-freeze-isolation.xml"
).read_text(encoding="utf-8")
STAGER = (
    ROOT / "tools/stage_pre_rsx_cursor_freeze_isolation_wp1285.py"
).read_text(encoding="utf-8")
PACKAGER = (
    ROOT / "scripts/package-pre-rsx-cursor-freeze-isolation-wp1285.sh"
).read_text(encoding="utf-8")
WP1214_REPORT = json.loads(
    (
        ROOT / "reports/renderer/wp1214-software-cursor-geometry-reuse.json"
    ).read_text(encoding="utf-8")
)


class Wp1285PreRsxCursorFreezeIsolationTests(unittest.TestCase):
    def test_trigger_records_wp1284_physical_failure_without_inventing_sbs_entry(self):
        trigger = REPORT["trigger"]
        self.assertEqual(trigger["user_report"], "wp1284 same issue")
        self.assertFalse(trigger["wp1284_runtime_stability_passed"])
        self.assertFalse(trigger["sbs_entry_separately_confirmed"])

    def test_exact_wp1215_image_removes_only_the_rsx_cursor_layer(self):
        baseline = REPORT["isolation_baseline"]
        self.assertEqual(
            baseline["exact_wp1215_eboot_sha256"],
            "7deaabc54a8f124248a237a079bc6c69bb8a53c1dce3746debe05d0c1fe6e3f8",
        )
        self.assertIn(baseline["exact_wp1215_eboot_sha256"], STAGER)
        self.assertIn(baseline["exact_wp1215_eboot_sha256"], PACKAGER)
        self.assertTrue(baseline["program_front_cache_included"])
        self.assertTrue(baseline["wp1214_mygui_cursor_toggle_included"])
        self.assertFalse(baseline["wp1216_rsx_cursor_packet_included"])
        self.assertFalse(baseline["post_wp1216_loading_changes_included"])

    def test_no_cursor_is_expected_and_not_a_failure_of_this_gate(self):
        expected = REPORT["expected_cursor_behavior"]
        self.assertFalse(expected["visible_on_physical_ps3"])
        self.assertTrue(expected["cursor_visibility_is_not_this_gate"])
        self.assertFalse(
            WP1214_REPORT["cursor_fix"]["physical_result"]["software_cursor_visible"]
        )
        self.assertIn("black-screen console freeze", expected["primary_gate"])

    def test_same_sbs_request_and_control_profile_precondition_are_retained(self):
        request = REPORT["video_request"]
        self.assertEqual(request["display_profile"], 4)
        self.assertTrue(request["retained_frame_packed_sentinel"])
        self.assertTrue(request["side_by_side_sentinel"])
        self.assertTrue(request["side_by_side_precedes_retained_frame_packed"])
        precondition = REPORT["test_precondition"]
        self.assertIn("OPENMWPS3-INPUT", precondition["action"])
        self.assertTrue(precondition["morrowind_game_saves_must_be_preserved"])
        self.assertTrue(precondition["cursor_absence_is_expected"])

    def test_package_advances_version_and_is_inventory_verified(self):
        package = REPORT["hardware_package"]
        self.assertEqual(package["version"], "02.31")
        self.assertEqual(package["files"], 407)
        self.assertEqual(package["directories"], 63)
        self.assertEqual(package["items"], 470)
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        self.assertIn('<value name="APP_VER" type="string">02.31</value>', PARAM)
        self.assertIn('<value name="VERSION" type="string">02.31</value>', PARAM)

    def test_stage_and_package_reject_saves_and_game_data(self):
        source = STAGER + PACKAGER
        self.assertIn("wp1204-frame-packed-hardware-request.enabled", source)
        self.assertIn("wp1205-1080p-side-by-side-request.enabled", source)
        self.assertIn("wp1211-world-phase-timing.enabled", source)
        for suffix in (".omwsave", ".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"):
            self.assertIn(suffix, source)

    def test_physical_result_clears_rsx_cursor_and_selects_program_cache_split(self):
        interpretation = REPORT["physical_interpretation"]
        self.assertIn("WP1216 RSX", interpretation["if_wp1285_boots"])
        self.assertIn("WP1214 versus WP1215", interpretation["if_wp1285_freezes"])
        self.assertIn("expected", interpretation["if_wp1285_boots_without_cursor"])
        self.assertFalse(interpretation["performance_claimed"])
        self.assertFalse(interpretation["rolling_baseline_promoted"])
        self.assertTrue(interpretation["physical_ps3_evidence"])
        self.assertTrue(interpretation["rsx_cursor_layer_cleared"])
        self.assertEqual(
            REPORT["status"],
            "physical_hardware_rejected_black_screen_console_freeze",
        )
        result = REPORT["physical_hardware_result"]
        self.assertEqual(result["user_report"], "1285 same shit")
        self.assertFalse(result["runtime_stability_passed"])
        self.assertIn("WP1214", interpretation["next_split"])


if __name__ == "__main__":
    unittest.main()
