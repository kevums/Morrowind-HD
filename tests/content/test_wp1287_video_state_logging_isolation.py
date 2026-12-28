import importlib.util
import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (
        ROOT
        / "reports/renderer/wp1287-video-state-logging-isolation.json"
    ).read_text(encoding="utf-8")
)
PARAM = (
    ROOT / "config/param-openmw-wp1287-video-state-logging-isolation.xml"
).read_text(encoding="utf-8")
STAGER = (
    ROOT / "tools/stage_video_state_logging_isolation_wp1287.py"
).read_text(encoding="utf-8")
PACKAGER = (
    ROOT / "scripts/package-video-state-logging-isolation-wp1287.sh"
).read_text(encoding="utf-8")
NATIVE_PACKAGER = (
    ROOT / "scripts/package-openmw-video-state-logging-nativepack-wp1287.sh"
).read_text(encoding="utf-8")
PATCH_TOOL_PATH = ROOT / "tools/patch_wp1214_video_state_logging_wp1287.py"
SPEC = importlib.util.spec_from_file_location("wp1287_patch", PATCH_TOOL_PATH)
PATCH_TOOL = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(PATCH_TOOL)


class Wp1287VideoStateLoggingIsolationTests(unittest.TestCase):
    def test_trigger_records_wp1286_failure_and_user_log_request(self):
        trigger = REPORT["trigger"]
        self.assertEqual(trigger["user_report"], "1286 same shit")
        self.assertTrue(trigger["exact_wp1214_executable_reproduced_failure"])
        self.assertTrue(trigger["executable_rollback_chain_cleared"])
        self.assertTrue(trigger["user_requested_next_run_logs"])

    def test_all_binary_substitutions_preserve_layout(self):
        occurrences = 0
        for old, new, count in PATCH_TOOL.REPLACEMENTS:
            self.assertEqual(len(old.encode("ascii")), len(new.encode("ascii")))
            occurrences += count
        isolation = REPORT["executable_isolation"]
        self.assertEqual(len(PATCH_TOOL.REPLACEMENTS), isolation["replacement_rules"])
        self.assertEqual(occurrences, isolation["replacement_occurrences"])
        self.assertTrue(isolation["all_replacements_equal_length"])
        self.assertFalse(isolation["elf_layout_changed"])

    def test_text_section_is_identical_to_wp1214(self):
        isolation = REPORT["executable_isolation"]
        self.assertEqual(
            isolation["wp1214_text_section_sha256"],
            isolation["wp1287_text_section_sha256"],
        )
        self.assertTrue(isolation["text_section_identical"])
        self.assertFalse(isolation["wp1215_program_front_cache_included"])
        self.assertFalse(isolation["wp1216_rsx_cursor_packet_included"])

    def test_persistent_state_is_bypassed_without_deletion(self):
        state = REPORT["state_isolation"]
        self.assertEqual(state["fresh_control_profile_slot"], "OPENMWPS3-W1287")
        self.assertTrue(state["existing_control_profile_preserved"])
        self.assertTrue(state["legacy_stereo_sentinel_paths_ignored_by_wp1287"])
        self.assertEqual(state["expected_initial_display_profile"], "720p60_mono")
        self.assertTrue(state["existing_morrowind_saves_preserved"])
        self.assertFalse(state["files_deleted_by_package"])

    def test_each_reported_log_path_is_unique_and_embedded(self):
        logs = REPORT["durable_logs"]
        paths = logs["paths"]
        self.assertEqual(len(paths), 13)
        self.assertEqual(len(set(paths)), len(paths))
        replacement_targets = {new for _, new, _ in PATCH_TOOL.REPLACEMENTS}
        self.assertTrue(set(paths).issubset(replacement_targets))
        self.assertTrue(logs["unique_to_wp1287"])
        self.assertFalse(logs["stale_prior_trace_ambiguity"])

    def test_package_is_pinned_verified_and_save_safe(self):
        package = REPORT["hardware_package"]
        self.assertEqual(package["version"], "02.33")
        self.assertEqual(
            package["sha256"],
            "80032b926e3e7c97dafe2e5a7c92680336ca2ce7de3922a2b44374d155cc0a1f",
        )
        self.assertEqual(package["files"], 407)
        self.assertEqual(package["directories"], 63)
        self.assertEqual(package["items"], 470)
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        self.assertIn('<value name="APP_VER" type="string">02.33</value>', PARAM)
        self.assertIn('<value name="VERSION" type="string">02.33</value>', PARAM)

    def test_stage_and_package_reject_saves_and_game_data(self):
        source = STAGER + PACKAGER
        for suffix in (".omwsave", ".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"):
            self.assertIn(suffix, source)
        self.assertIn("wp1204-frame-packed-hardware-request.enabled", source)
        self.assertIn("wp1205-1080p-side-by-side-request.enabled", source)

    def test_native_packager_checks_new_and_rejects_stale_keys(self):
        self.assertIn("OPENMWPS3-W1287", NATIVE_PACKAGER)
        self.assertIn("OPENMWPS3-INPUT", NATIVE_PACKAGER)
        self.assertIn("openmw_ps3_w1287_rsx_init_trace.txt", NATIVE_PACKAGER)
        self.assertIn("openmw_ps3_wp936_rsx_init_trace.txt", NATIVE_PACKAGER)

    def test_physical_claims_remain_pending(self):
        interpretation = REPORT["physical_interpretation"]
        self.assertFalse(interpretation["physical_ps3_evidence"])
        self.assertFalse(interpretation["performance_claimed"])
        self.assertFalse(interpretation["stereo_claimed"])
        self.assertFalse(interpretation["cursor_claimed"])
        self.assertFalse(interpretation["rolling_baseline_promoted"])


if __name__ == "__main__":
    unittest.main()
