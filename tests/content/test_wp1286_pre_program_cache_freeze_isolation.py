import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (
        ROOT
        / "reports/renderer/wp1286-pre-program-cache-freeze-isolation.json"
    ).read_text(encoding="utf-8")
)
PARAM = (
    ROOT / "config/param-openmw-wp1286-pre-program-cache-freeze-isolation.xml"
).read_text(encoding="utf-8")
STAGER = (
    ROOT / "tools/stage_pre_program_cache_freeze_isolation_wp1286.py"
).read_text(encoding="utf-8")
PACKAGER = (
    ROOT / "scripts/package-pre-program-cache-freeze-isolation-wp1286.sh"
).read_text(encoding="utf-8")
WP1214_REPORT = json.loads(
    (
        ROOT / "reports/renderer/wp1214-software-cursor-geometry-reuse.json"
    ).read_text(encoding="utf-8")
)


class Wp1286PreProgramCacheFreezeIsolationTests(unittest.TestCase):
    def test_trigger_records_wp1285_failure_and_clears_rsx_cursor(self):
        trigger = REPORT["trigger"]
        self.assertEqual(trigger["user_report"], "1285 same shit")
        self.assertFalse(trigger["wp1285_runtime_stability_passed"])
        self.assertTrue(trigger["wp1216_rsx_cursor_layer_cleared"])

    def test_exact_wp1214_image_removes_program_and_rsx_cursor_layers(self):
        baseline = REPORT["isolation_baseline"]
        self.assertEqual(
            baseline["exact_wp1214_eboot_sha256"],
            "0c3411abffeb0625b17639486623ab015c316189691fb900c0b3ab16d6b79c67",
        )
        self.assertIn(baseline["exact_wp1214_eboot_sha256"], STAGER)
        self.assertIn(baseline["exact_wp1214_eboot_sha256"], PACKAGER)
        self.assertTrue(baseline["geometry_description_bypass_included"])
        self.assertTrue(baseline["wp1214_mygui_cursor_toggle_included"])
        self.assertFalse(baseline["wp1215_program_front_cache_included"])
        self.assertFalse(baseline["wp1216_rsx_cursor_packet_included"])
        self.assertFalse(baseline["post_wp1216_loading_changes_included"])

    def test_prior_wp1214_result_is_used_with_an_explicit_boundary(self):
        prior = REPORT["prior_physical_evidence"]
        self.assertEqual(prior["wp1214_result"], "no software cursor")
        self.assertTrue(prior["wp1214_reached_observable_ui"])
        self.assertFalse(
            WP1214_REPORT["cursor_fix"]["physical_result"]["software_cursor_visible"]
        )
        self.assertIn("not a new stability", prior["boundary"])

    def test_current_state_is_preserved_for_the_one_executable_split(self):
        video = REPORT["video_request"]
        self.assertTrue(video["retained_frame_packed_sentinel"])
        self.assertTrue(video["retained_side_by_side_sentinel"])
        self.assertTrue(video["saved_selection_precedes_request_sentinels"])
        self.assertIn("Install directly", video["test_instruction"])

    def test_no_cursor_is_expected_and_not_the_gate(self):
        expected = REPORT["expected_cursor_behavior"]
        self.assertFalse(expected["visible_on_physical_ps3"])
        self.assertTrue(expected["cursor_visibility_is_not_this_gate"])
        self.assertIn("black-screen console freeze", expected["primary_gate"])

    def test_package_advances_version_and_is_inventory_verified(self):
        package = REPORT["hardware_package"]
        self.assertEqual(package["version"], "02.32")
        self.assertEqual(package["files"], 407)
        self.assertEqual(package["directories"], 63)
        self.assertEqual(package["items"], 470)
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        self.assertIn('<value name="APP_VER" type="string">02.32</value>', PARAM)
        self.assertIn('<value name="VERSION" type="string">02.32</value>', PARAM)

    def test_stage_and_package_reject_saves_and_game_data(self):
        source = STAGER + PACKAGER
        self.assertIn("wp1204-frame-packed-hardware-request.enabled", source)
        self.assertIn("wp1205-1080p-side-by-side-request.enabled", source)
        self.assertIn("wp1211-world-phase-timing.enabled", source)
        for suffix in (".omwsave", ".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"):
            self.assertIn(suffix, source)

    def test_result_is_a_two_way_program_cache_bisection(self):
        interpretation = REPORT["physical_interpretation"]
        self.assertIn("program-front-cache", interpretation["if_wp1286_boots"])
        self.assertIn("installed control-profile", interpretation["if_wp1286_freezes"])
        self.assertIn("expected", interpretation["if_wp1286_boots_without_cursor"])
        self.assertFalse(interpretation["performance_claimed"])
        self.assertFalse(interpretation["rolling_baseline_promoted"])
        self.assertTrue(interpretation["physical_ps3_evidence"])
        self.assertEqual(
            interpretation["observed_outcome"], "black screen/console freeze"
        )

    def test_physical_failure_clears_the_executable_rollback_chain(self):
        result = REPORT["physical_result"]
        self.assertEqual(result["user_report"], "1286 same shit")
        self.assertFalse(result["runtime_stability_passed"])
        self.assertTrue(result["exact_wp1214_executable_reproduced_failure"])
        self.assertTrue(result["executable_rollback_chain_cleared"])

    def test_wp1214_manifest_diff_is_only_metadata_and_sbs_request(self):
        comparison = REPORT["wp1214_payload_comparison"]
        self.assertEqual(comparison["wp1214_payload_files"], 406)
        self.assertEqual(comparison["wp1286_payload_files"], 407)
        self.assertEqual(comparison["unchanged_files"], 405)
        self.assertEqual(comparison["changed_files"], ["PARAM.SFO"])
        self.assertEqual(
            comparison["added_files"],
            ["USRDIR/openmw/wp1205-1080p-side-by-side-request.enabled"],
        )
        self.assertEqual(comparison["removed_files"], [])
        self.assertTrue(comparison["eboot_identical"])


if __name__ == "__main__":
    unittest.main()
