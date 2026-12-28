import json
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
STAGE = ROOT / "tools/stage_owned_goty_bounded_resource_cache_wp1060.py"
RUNNER = ROOT / "scripts/run-owned-goty-bounded-resource-cache-rpcs3-wp1060.ps1"
PACKAGE = ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1060.sh"
BASE_RUNNER = ROOT / "scripts/run-owned-goty-canonical-race-traversal-rpcs3-wp1055.ps1"
SELECTION_RUNNER = ROOT / "scripts/run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1"


class BoundedResourceCacheArtifactContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = STAGE.read_text(encoding="utf-8")
        cls.runner = RUNNER.read_text(encoding="utf-8-sig")
        cls.package = PACKAGE.read_text(encoding="utf-8")
        cls.base_runner = BASE_RUNNER.read_text(encoding="utf-8-sig")
        cls.selection_runner = SELECTION_RUNNER.read_text(encoding="utf-8-sig")

    def test_stage_derives_only_eboot_and_sentinel_from_wp1059(self):
        self.assertIn('"source_work_package": "WP-1059"', self.stage)
        self.assertIn('"stage_files": 376', self.stage)
        self.assertIn('"only_payload_changes_from_wp1059"', self.stage)
        self.assertIn("output_entries != expected_entries", self.stage)
        self.assertIn("owner_content_linked_not_copied", self.stage)

    def test_stage_is_single_player_and_nonphysical(self):
        self.assertIn('"explicit_session_selector"] == "single-player"', self.stage)
        self.assertIn('not source_result["network_layer_expected"]', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)
        self.assertIn('"physical_ps3_evidence": False', self.stage)

    def test_runner_inherits_canonical_race_gate(self):
        self.assertIn(
            "run-owned-goty-canonical-race-selection-rpcs3-wp1059.ps1",
            self.runner,
        )
        self.assertIn("wp1059_gate_passed", self.runner)
        self.assertIn("wp1057_dock_collision_continuity", self.runner)
        self.assertIn("wp1059_race_selected", self.runner)
        self.assertIn("cell_enomem_lines", self.runner)
        self.assertIn("fatal_lines", self.runner)

    def test_runner_proves_bounded_lookup_without_visual_suppression(self):
        self.assertIn("OPENMW_PS3_NATIVE_RESOURCE_CACHE schema=1", self.runner)
        self.assertIn("geometrySlots -lt $legacyGeometryMissFloor", self.runner)
        self.assertIn("textureSlots -lt $legacyTextureMissFloor", self.runner)
        self.assertIn("wp1060_geometry_suppressed = $false", self.runner)
        self.assertIn("wp1060_textures_suppressed = $false", self.runner)
        self.assertIn("wp1060_physical_ps3_performance_claimed = $false", self.runner)

    def test_inherited_runners_accept_exact_wp1060_eboot(self):
        expected = "00f1e72b904737dfbd0c7d5ffd962794de4fb63e1064fc2e46ba67d18f174c17"
        self.assertIn(expected, self.base_runner)
        self.assertIn(expected, self.selection_runner)
        self.assertIn("bounded_resource_cache_lookup_enabled", self.base_runner)
        self.assertIn("bounded_resource_cache_lookup_enabled", self.selection_runner)
        self.assertIn(
            "$chargenWorldSuspendPattern = if ($selectionStage)",
            self.base_runner,
        )

    def test_cell_pipeline_is_complete(self):
        for command in (
            "ppu-strip",
            "sprxlinker",
            "verify_ps3_linked_elf_import_table.py",
            "make_self_npdrm",
        ):
            self.assertIn(command, self.package)


if __name__ == "__main__":
    unittest.main()
