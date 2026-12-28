import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1284-sbs-freeze-isolation.json").read_text(
        encoding="utf-8"
    )
)
PARAM = (ROOT / "config/param-openmw-wp1284-sbs-freeze-isolation.xml").read_text(
    encoding="utf-8"
)
STAGER = (ROOT / "tools/stage_sbs_freeze_isolation_wp1284.py").read_text(
    encoding="utf-8"
)
PACKAGER = (ROOT / "scripts/package-sbs-freeze-isolation-wp1284.sh").read_text(
    encoding="utf-8"
)
RUNTIME = (ROOT / "platform/ps3/frontend/Ps3PreGameRuntime.cpp").read_text(
    encoding="utf-8"
)


class Wp1284SbsFreezeIsolationTests(unittest.TestCase):
    def test_trigger_records_wp1251_physical_rejection(self):
        trigger = REPORT["trigger"]
        self.assertEqual(trigger["user_report"], "1251 black screen/console freeze")
        self.assertFalse(trigger["wp1251_runtime_stability_passed"])
        self.assertTrue(trigger["post_wp1216_loading_changes_cleared"])

    def test_isolation_keeps_exact_wp1216_cursor_executable(self):
        baseline = REPORT["isolation_baseline"]
        self.assertEqual(
            baseline["exact_wp1216_eboot_sha256"],
            "fca7fbf5ad81849658383bc303656d20cbe232f548af773bb856b1144cc5cb29",
        )
        self.assertIn(baseline["exact_wp1216_eboot_sha256"], STAGER)
        self.assertIn(baseline["exact_wp1216_eboot_sha256"], PACKAGER)
        self.assertFalse(baseline["engine_or_renderer_code_changes"])
        self.assertFalse(baseline["settings_changes"])
        self.assertFalse(baseline["save_format_changes"])

    def test_sbs_request_is_present_and_supersedes_retained_frame_packed(self):
        request = REPORT["video_request"]
        self.assertEqual(request["display_profile"], 4)
        self.assertEqual(request["surface"], [1920, 1080])
        self.assertEqual(request["eye_surface"], [960, 1080])
        self.assertTrue(request["retained_frame_packed_sentinel"])
        self.assertTrue(request["side_by_side_sentinel"])
        self.assertTrue(request["side_by_side_precedes_retained_frame_packed"])
        frame_pos = RUNTIME.index("if (framePackedRequested &&")
        sbs_pos = RUNTIME.index("if (sideBySide1080pRequested()")
        self.assertLess(frame_pos, sbs_pos)
        self.assertIn("supersedes_wp1204=1", RUNTIME)

    def test_control_profile_precondition_is_explicit_and_save_scoped(self):
        precondition = REPORT["test_precondition"]
        self.assertTrue(precondition["required_for_conclusive_split"])
        self.assertIn("OPENMWPS3-INPUT", precondition["action"])
        self.assertTrue(precondition["morrowind_game_saves_must_be_preserved"])
        self.assertTrue(REPORT["video_request"]["saved_selection_precedes_request_sentinels"])

    def test_package_advances_version_and_is_inventory_verified(self):
        package = REPORT["hardware_package"]
        self.assertEqual(package["version"], "02.30")
        self.assertEqual(package["files"], 407)
        self.assertEqual(package["directories"], 63)
        self.assertEqual(package["items"], 470)
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        self.assertIn('<value name="APP_VER" type="string">02.30</value>', PARAM)
        self.assertIn('<value name="VERSION" type="string">02.30</value>', PARAM)

    def test_stage_and_package_require_both_video_sentinels_and_reject_data(self):
        source = STAGER + PACKAGER
        self.assertIn("wp1204-frame-packed-hardware-request.enabled", source)
        self.assertIn("wp1205-1080p-side-by-side-request.enabled", source)
        self.assertIn("wp1211-world-phase-timing.enabled", source)
        for suffix in (".omwsave", ".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"):
            self.assertIn(suffix, source)

    def test_physical_result_rejects_sbs_and_selects_pre_rsx_cursor_split(self):
        interpretation = REPORT["physical_interpretation"]
        self.assertIn("frame-packed HDMI", interpretation["if_wp1284_boots_in_sbs"])
        self.assertIn("software-cursor", interpretation["if_wp1284_freezes_in_sbs"])
        self.assertIn("inconclusive", interpretation["if_display_remains_frame_packed"])
        self.assertFalse(interpretation["performance_claimed"])
        self.assertFalse(interpretation["rolling_baseline_promoted"])
        self.assertTrue(interpretation["physical_ps3_evidence"])
        self.assertEqual(
            REPORT["status"],
            "physical_hardware_rejected_black_screen_console_freeze",
        )
        result = REPORT["physical_hardware_result"]
        self.assertEqual(result["user_report"], "wp1284 same issue")
        self.assertFalse(result["runtime_stability_passed"])
        self.assertEqual(result["sbs_entry_observed"], "not_reported")
        self.assertFalse(interpretation["frame_packed_as_unique_cause_cleared"])
        self.assertIn("WP1215", interpretation["next_split"])


if __name__ == "__main__":
    unittest.main()
