import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "b2c5a5e4beffdad64e53a2fc8572ace445d1bf60c42fa7e0f84c03993b7568ec"
MEMORY_FLOOR = 12_582_912


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class BoundedReferenceCollectionContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT
            / "overlays/openmw-0.51.0/wp1200-ps3-bounded-reference-collection.patch"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-bounded-reference-collection-rpcs3-wp1200.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_ps3_bounded_reference_collection_hardware_wp1200.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1200-bounded-reference-collection-presets.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = {
            preset: json.loads((ROOT / path / "result.json").read_text(encoding="utf-8-sig"))
            for preset, path in {
                "performance": "reports/runtime/wp1200-performance-reference-collection-rpcs3-0001",
                "balanced": "reports/runtime/wp1200-balanced-reference-collection-rpcs3-0001",
                "quality": "reports/runtime/wp1200-quality-reference-collection-rpcs3-0001",
            }.items()
        }
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1200-bounded-reference-collection-hardware-save-safe"
        )

    def test_collection_is_per_cell_globally_bounded_and_exact(self) -> None:
        for source in (
            "class Ps3BoundedReferenceCollector",
            "mNearest.reserve(limit)",
            "std::push_heap(mNearest.begin(), mNearest.end(), RankLess())",
            "std::pop_heap(mNearest.begin(), mNearest.end(), RankLess())",
            "auto node = cellRefs.extract(cellRefs.begin())",
            "candidateLimit == 0 ? refs : cellRefs",
            "coverage_reduced=0 active_grid_unchanged=1",
            "global_map_materialized=%d",
        ):
            self.assertIn(source, self.patch)
        self.assertIn("destination.erase(ref.mRefNum)", self.patch)
        self.assertIn("destination.insert_or_assign", self.patch)
        self.assertNotIn("+        const std::size_t ps3CollectedRefs = refs.size();", self.patch)

    def test_runtime_preserves_coverage_and_bounds_collection(self) -> None:
        expected = {
            "performance": (0, 0, 0, 0, 9459.307, 0, 22_650_880),
            "balanced": (8, 420, 159, 524, 14188.96, 108, 20_029_440),
            "quality": (13, 1821, 214, 3633, 18918.613, 140, 13_082_624),
        }
        for preset, result in self.runtime.items():
            markers, refs, peak_cell, avoided, view, instances, memory = expected[preset]
            self.assertTrue(result["passed"])
            self.assertEqual(result["eboot_sha256"], EBOOT_SHA256)
            self.assertTrue(result["reference_collection_policy_observed"])
            self.assertEqual(result["reference_collection_runtime_markers"], markers)
            self.assertEqual(result["reference_collection_maximum_collected_refs"], refs)
            self.assertEqual(result["reference_collection_maximum_peak_cell_entries"], peak_cell)
            self.assertEqual(result["reference_collection_total_full_map_entries_avoided"], avoided)
            self.assertLessEqual(result["reference_collection_maximum_collector_capacity"], 48)
            self.assertTrue(result["paged_object_coverage_preserved"])
            self.assertEqual(result["total_object_instances_accepted"], instances)
            self.assertAlmostEqual(result["observed_terrain_view_distance"], view, places=3)
            self.assertEqual(result["minimum_available_bytes"], memory)
            self.assertGreaterEqual(memory, MEMORY_FLOOR)
            self.assertTrue(result["visible_water_gate_passed"])
            self.assertTrue(result["ps3_controller_ui_observed"])
            self.assertTrue(result["pregame_record_restored"])
            self.assertEqual(result["cell_enomem_lines"], 0)
            self.assertEqual(result["fatal_lines"], 0)

    def test_runner_rejects_global_map_and_requires_positive_aggregate_avoidance(self) -> None:
        self.assertIn("$globalMap -eq 0", self.runner)
        self.assertIn("$capacity -le 48", self.runner)
        self.assertIn("$totalEntriesAvoided -gt 0", self.runner)
        self.assertIn("bounded_nearest_selection_gate_passed", self.runner)

    def test_ui_baseline_is_playstation_not_xbox(self) -> None:
        ui = self.report["controller_ui"]
        self.assertEqual(ui["presentation"], "playstation")
        self.assertEqual(ui["face_glyphs"], ["cross", "circle", "square", "triangle"])
        self.assertEqual(ui["dpad_glyphs"], "psx")
        self.assertFalse(ui["legacy_xbox_presentation"])
        self.assertTrue(ui["rpcs3_runtime_resolved"])

    def test_hardware_update_is_verified_save_safe_and_ps3_native(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), package["sha256"])
        self.assertEqual(package["version"], "02.13")
        self.assertEqual(package["title_id"], "OMWP00010")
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
                / "artifacts/updates/wp1200-v2.13-bounded-reference-collection-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 402)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 465)


if __name__ == "__main__":
    unittest.main()
