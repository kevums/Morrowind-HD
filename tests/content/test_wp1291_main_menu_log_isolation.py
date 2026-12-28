import importlib.util
import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = json.loads(
    (ROOT / "reports/renderer/wp1291-main-menu-log-isolation.json").read_text(
        encoding="utf-8"
    )
)
PARAM = (
    ROOT / "config/param-openmw-wp1291-main-menu-log-isolation.xml"
).read_text(encoding="utf-8")
STAGER = (ROOT / "tools/stage_main_menu_log_isolation_wp1291.py").read_text(
    encoding="utf-8"
)
PACKAGER = (
    ROOT / "scripts/package-main-menu-log-isolation-wp1291.sh"
).read_text(encoding="utf-8")
GENERIC_PACKAGER = (
    ROOT / "scripts/package-physical-video-handoff-wp939.sh"
).read_text(encoding="utf-8")
PATCH_TOOL_PATH = ROOT / "tools/patch_wp1287_linked_menu_logging_wp1291.py"
SPEC = importlib.util.spec_from_file_location("wp1291_patch", PATCH_TOOL_PATH)
PATCH_TOOL = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(PATCH_TOOL)


class Wp1291MainMenuLogIsolationTests(unittest.TestCase):
    def test_user_hypothesis_is_preserved_as_trigger(self):
        trigger = REPORT["trigger"]
        self.assertIn("entering the game world", trigger["user_hypothesis"])
        self.assertFalse(trigger["wp1287_openmw_skip_menu"])
        self.assertEqual(trigger["wp1287_bundled_chargen_route_sentinels"], 6)
        self.assertTrue(trigger["hypothesis_was_actionable"])

    def test_equal_length_patch_uses_the_locked_linked_image(self):
        occurrences = 0
        for old, new, count in PATCH_TOOL.REPLACEMENTS:
            self.assertEqual(len(old.encode("ascii")), len(new.encode("ascii")))
            occurrences += count
        executable = REPORT["executable"]
        self.assertEqual(PATCH_TOOL.EXPECTED_INPUT_SHA256, executable["source_sha256"])
        self.assertEqual(len(PATCH_TOOL.REPLACEMENTS), executable["replacement_rules"])
        self.assertEqual(occurrences, executable["replacement_occurrences"])
        self.assertFalse(executable["code_bytes_changed"])
        self.assertFalse(executable["elf_layout_changed"])
        self.assertTrue(executable["linked_import_table_verified"])

    def test_route_and_stereo_automation_is_removed(self):
        isolation = REPORT["route_isolation"]
        self.assertEqual(len(isolation["removed_chargen_route_sentinels"]), 6)
        self.assertEqual(len(isolation["removed_stereo_request_sentinels"]), 2)
        self.assertFalse(isolation["automatic_world_route"])
        self.assertFalse(isolation["automatic_new_game"])
        self.assertFalse(isolation["skip_menu"])
        self.assertEqual(isolation["expected_first_openmw_state"], "main_menu")
        for path in isolation["removed_chargen_route_sentinels"]:
            self.assertIn(path.removeprefix("USRDIR/openmw/"), STAGER + PACKAGER)

    def test_package_verifier_has_explicit_forbidden_path_support(self):
        self.assertIn("OPENMW_PS3_PHYSICAL_FORBID_PATHS", GENERIC_PACKAGER)
        self.assertIn('variant_forbid_args+=(--forbid-path', GENERIC_PACKAGER)
        self.assertIn("OPENMW_PS3_PHYSICAL_FORBID_PATHS", PACKAGER)
        self.assertIn("wp1291-main-menu-log-isolation.enabled", PACKAGER)

    def test_durable_paths_are_fresh_and_complete(self):
        paths = REPORT["durable_logs"]["paths"]
        self.assertEqual(len(paths), 13)
        self.assertEqual(len(set(paths)), 13)
        self.assertTrue(all("1291" in path for path in paths))
        replacement_targets = {new for _, new, _ in PATCH_TOOL.REPLACEMENTS}
        self.assertTrue(
            all(any(target in path for target in replacement_targets) for path in paths)
        )

    def test_package_is_verified_save_safe_and_versioned(self):
        package = REPORT["hardware_package"]
        self.assertEqual(package["version"], "02.34")
        self.assertEqual(
            package["sha256"],
            "f7f608a148eb2c6bf49616c4759437beaf742c56b379da1d74a3dfd41d30588b",
        )
        self.assertEqual(package["files"], 400)
        self.assertEqual(package["directories"], 63)
        self.assertEqual(package["items"], 463)
        self.assertTrue(package["verified"])
        self.assertTrue(package["save_safe"])
        self.assertFalse(package["save_fixture_included"])
        self.assertFalse(package["bethesda_or_mod_content_included"])
        self.assertIn('<value name="APP_VER" type="string">02.34</value>', PARAM)
        self.assertIn('<value name="VERSION" type="string">02.34</value>', PARAM)

    def test_physical_claims_remain_pending(self):
        interpretation = REPORT["physical_interpretation"]
        self.assertFalse(interpretation["physical_ps3_evidence"])
        self.assertFalse(interpretation["main_menu_claimed"])
        self.assertFalse(interpretation["runtime_stability_claimed"])
        self.assertFalse(interpretation["rolling_baseline_promoted"])


if __name__ == "__main__":
    unittest.main()
