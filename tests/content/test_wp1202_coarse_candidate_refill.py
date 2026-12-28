import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "77704533f3f35cc91f51a9d03415eaf4337bb3e667f19f8bd91be4a1b42aead1"
MEMORY_FLOOR = 12_582_912


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class CoarseCandidateRefillContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT / "overlays/openmw-0.51.0/wp1202-ps3-coarse-candidate-refill.patch"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-coarse-candidate-refill-rpcs3-wp1202.ps1"
        ).read_text(encoding="utf-8")
        cls.legacy_runner = (
            ROOT / "scripts/run-ps3-renderer-preset-rpcs3-wp1197.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_ps3_coarse_candidate_refill_hardware_wp1202.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT / "reports/renderer/wp1202-coarse-candidate-refill-presets.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = {
            preset: json.loads((ROOT / path / "result.json").read_text(encoding="utf-8-sig"))
            for preset, path in {
                "performance": "reports/runtime/wp1202-performance-coarse-refill-rpcs3-0001",
                "balanced": "reports/runtime/wp1202-balanced-coarse-refill-rpcs3-0001",
                "quality": "reports/runtime/wp1202-quality-coarse-refill-rpcs3-0001",
            }.items()
        }
        cls.stage_root = (
            ROOT / "artifacts/diagnostics/wp1202-coarse-candidate-refill-hardware-save-safe"
        )

    def test_patch_expands_only_coarse_candidates_and_keeps_hard_budgets(self) -> None:
        self.assertIn("-            return { 8, 2, 4, 8192 };", self.patch)
        self.assertIn("+            return { 32, 2, 4, 8192 };", self.patch)
        self.assertNotIn("return { 48, 16, 10, 32768 };\n+", self.patch)
        self.assertNotIn("return { 32, 8, 8, 16384 };\n+", self.patch)
        for source in (
            "OPENMW_PS3_WP1202_COARSE_CANDIDATE_REFILL",
            "OPENMW_PS3_WP1202_CANDIDATE_REFILL_CHUNK",
            "ps3CachedSizeRejects",
            "ps3HiddenMarkerRejects",
            "ps3MissingModelRejects",
            "ps3DisabledRejects",
            "ps3RadiusRejects",
            "template_budget_rejects=%u",
            "vertex_budget_rejects=%u",
        ):
            self.assertIn(source, self.patch)

    def test_quality_restores_two_coarse_chunks_with_fixed_realization_limits(self) -> None:
        expected = {
            "performance": (0, 0, 0, 0, 0, 0, 9459.307, 0, 23_961_600),
            "balanced": (8, 0, 0, 0, 352, 238, 14188.96, 108, 20_291_584),
            "quality": (13, 2, 4, 37, 528, 350, 18918.613, 144, 13_213_696),
        }
        for preset, result in self.runtime.items():
            markers, chunks, coarse_instances, coarse_examined, selected, examined, view, instances, memory = expected[preset]
            self.assertTrue(result["passed"])
            self.assertEqual(result["eboot_sha256"], EBOOT_SHA256)
            self.assertTrue(result["coarse_candidate_refill_policy_observed"])
            self.assertTrue(result["coarse_candidate_refill_chunk_expectation_met"])
            self.assertTrue(result["coarse_candidate_refill_bounded"])
            self.assertEqual(result["coarse_candidate_refill_runtime_markers"], markers)
            self.assertEqual(result["coarse_candidate_refill_chunks"], chunks)
            self.assertEqual(result["coarse_candidate_refill_instances"], coarse_instances)
            self.assertEqual(result["coarse_candidate_refill_candidates_examined"], coarse_examined)
            self.assertEqual(result["nearest_first_total_refs_selected"], selected)
            self.assertEqual(result["nearest_first_total_refs_examined"], examined)
            self.assertEqual(result["total_object_instances_accepted"], instances)
            self.assertAlmostEqual(result["observed_terrain_view_distance"], view, places=3)
            self.assertEqual(result["minimum_available_bytes"], memory)
            self.assertGreaterEqual(memory, MEMORY_FLOOR)
            self.assertTrue(result["visible_water_gate_passed"])
            self.assertTrue(result["distant_terrain_enabled"])
            self.assertTrue(result["ps3_controller_ui_observed"])
            self.assertTrue(result["direct_save_read_observed"])
            self.assertTrue(result["pregame_record_restored"])
            self.assertEqual(result["cell_enomem_lines"], 0)
            self.assertEqual(result["fatal_lines"], 0)
        quality = self.runtime["quality"]
        self.assertEqual(quality["coarse_candidate_refill_radius_rejects"], 33)
        self.assertEqual(quality["nearest_first_early_exit_markers"], 12)

    def test_runner_proves_chunk_bounds_and_legacy_defaults_remain_replayable(self) -> None:
        for source in (
            "$pool -le $expectedPoolLimit",
            "$examined -le $pool",
            "$accepted -le $target",
            "$coarseChunks -eq 2",
            "$coarseInstances -eq 4",
            "ExpectedPagedObjectInstances",
        ):
            self.assertIn(source, self.runner)
        self.assertIn("[int] $ExpectedCoarseCandidates = 8", self.legacy_runner)

    def test_ui_remains_playstation(self) -> None:
        ui = self.report["controller_ui"]
        self.assertEqual(ui["presentation"], "playstation")
        self.assertEqual(ui["face_glyphs"], ["cross", "circle", "square", "triangle"])
        self.assertFalse(ui["legacy_xbox_presentation"])
        self.assertTrue(ui["rpcs3_runtime_resolved"])

    def test_hardware_update_is_verified_and_save_safe(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), package["sha256"])
        self.assertEqual(package["version"], "02.15")
        self.assertEqual(package["title_id"], "OMWP00010")
        self.assertIn("bethesda_game_data_included", self.stager)
        stage_result = json.loads((self.stage_root / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(stage_result["object_paging_budgets"]["coarse"], [32, 2, 4, 8192])
        self.assertEqual(list((self.stage_root / "stage").rglob("*.omwsave")), [])
        blocked = {".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2"}
        self.assertFalse(
            any(
                path.suffix.casefold() in blocked
                for path in (self.stage_root / "stage").rglob("*")
                if path.is_file()
            )
        )
        verification = json.loads(
            (
                ROOT
                / "artifacts/updates/wp1202-v2.15-coarse-candidate-refill-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 404)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 467)


if __name__ == "__main__":
    unittest.main()
