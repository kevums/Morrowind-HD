import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "1a319e265a23c9cd6063adb5103e12b18884af0031857209ee7404043160a6d5"
MEMORY_FLOOR = 12_582_912


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class AdaptiveObjectPagingContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT / "overlays/openmw-0.51.0/wp1197-ps3-adaptive-object-paging.patch"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-renderer-preset-rpcs3-wp1197.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_ps3_adaptive_object_paging_hardware_wp1197.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1197-adaptive-object-paging-presets.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = {
            preset: json.loads((ROOT / path / "result.json").read_text(encoding="utf-8-sig"))
            for preset, path in {
                "performance": "reports/runtime/wp1197-performance-adaptive-rpcs3-0002",
                "balanced": "reports/runtime/wp1197-balanced-adaptive-rpcs3-0002",
                "quality": "reports/runtime/wp1197-quality-adaptive-rpcs3-0003",
            }.items()
        }
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1197-adaptive-object-paging-hardware-save-safe"
        )

    def test_chunk_size_budgets_are_ps3_only_and_reproducible(self) -> None:
        self.assertIn("OPENMW_PS3_BOUNDED_OBJECT_PAGING", self.patch)
        for source in (
            "return { 48, 16, 10, 32768 }",
            "return { 32, 8, 8, 16384 }",
            "return { 8, 2, 4, 8192 }",
            "OPENMW_PS3_WP1197_ADAPTIVE_OBJECT_PAGING",
            "candidate_budget=%u instance_budget=%u",
        ):
            self.assertIn(source, self.patch)
        self.assertNotIn("%zu", self.patch)

    def test_final_binary_passes_every_preset_boundary(self) -> None:
        expected = {
            "performance": (9459.307, 0, 23_830_528),
            "balanced": (14188.96, 108, 20_029_440),
            "quality": (18918.613, 140, 13_082_624),
        }
        for preset, result in self.runtime.items():
            view, instances, memory = expected[preset]
            self.assertTrue(result["passed"])
            self.assertEqual(result["eboot_sha256"], EBOOT_SHA256)
            self.assertAlmostEqual(result["observed_terrain_view_distance"], view, places=3)
            self.assertEqual(result["total_object_instances_accepted"], instances)
            self.assertEqual(result["minimum_available_bytes"], memory)
            self.assertGreaterEqual(result["minimum_available_bytes"], MEMORY_FLOOR)
            self.assertEqual(result["terrain_base_resource_submitted"], 9)
            self.assertTrue(result["compact_water_grid_observed"])
            self.assertTrue(result["shared_water_frames_observed"])
            self.assertTrue(result["ps3_controller_ui_observed"])
            self.assertTrue(result["pregame_record_restored"])
            self.assertEqual(result["cell_enomem_lines"], 0)
            self.assertEqual(result["fatal_lines"], 0)

    def test_preset_runner_allows_only_performance_to_skip_outer_paging(self) -> None:
        self.assertIn("$pagedObjectChunksRequired = $Preset -ne 'Performance'", self.runner)
        self.assertEqual(self.runtime["performance"]["object_chunk_markers"], 0)
        for preset in ("balanced", "quality"):
            self.assertGreater(self.runtime[preset]["object_chunk_markers"], 0)
            self.assertGreater(self.runtime[preset]["object_chunks_with_output"], 0)

    def test_hardware_stage_and_package_are_save_safe(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), package["sha256"])
        self.assertEqual(package["version"], "02.10")
        self.assertIn("bethesda_game_data_included", self.stager)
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
                / "artifacts/updates/wp1197-v2.10-adaptive-object-paging-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 399)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 462)


if __name__ == "__main__":
    unittest.main()
