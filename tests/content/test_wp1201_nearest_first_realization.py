import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "9deb95226fe9c0622a10ea60678cf3ae2901dd35401ebf3c7b2fb660116aac49"
MEMORY_FLOOR = 12_582_912


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class NearestFirstRealizationContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT
            / "overlays/openmw-0.51.0/wp1201-ps3-nearest-first-realization.patch"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-nearest-first-realization-rpcs3-wp1201.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_ps3_nearest_first_realization_hardware_wp1201.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT / "reports/renderer/wp1201-nearest-first-realization-presets.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = {
            preset: json.loads((ROOT / path / "result.json").read_text(encoding="utf-8-sig"))
            for preset, path in {
                "performance": "reports/runtime/wp1201-performance-nearest-first-rpcs3-0001",
                "balanced": "reports/runtime/wp1201-balanced-nearest-first-rpcs3-0001",
                "quality": "reports/runtime/wp1201-quality-nearest-first-rpcs3-0001",
            }.items()
        }
        cls.stage_root = (
            ROOT / "artifacts/diagnostics/wp1201-nearest-first-realization-hardware-save-safe"
        )

    def test_realization_is_nearest_first_and_releases_map_nodes(self) -> None:
        for source in (
            "order=distance_then_refnum storage=contiguous",
            "ps3OrderedRefs.reserve(refs.size())",
            "return leftDistance < rightDistance",
            "return left.first < right.first",
            "refs.clear()",
            "ps3AcceptedInstances >= ps3Budget.mInstances",
            "ps3CandidateRefsUnvisited = refRange.size() - ps3CandidateRefsExamined",
            "candidate_set=unchanged active_grid_unchanged=1",
        ):
            self.assertIn(source, self.patch)
        self.assertIn("if (activeGrid)\n+            collectChunkNodes(refs);", self.patch)

    def test_runtime_skips_template_work_without_losing_instances(self) -> None:
        expected = {
            "performance": (0, 0, 0, 0, 0, 9459.307, 0, 23_830_528),
            "balanced": (8, 352, 238, 114, 7, 14188.96, 108, 19_767_296),
            "quality": (13, 480, 329, 151, 10, 18918.613, 140, 13_213_696),
        }
        for preset, result in self.runtime.items():
            markers, selected, examined, unvisited, early, view, instances, memory = expected[preset]
            self.assertTrue(result["passed"])
            self.assertEqual(result["eboot_sha256"], EBOOT_SHA256)
            self.assertTrue(result["nearest_first_policy_observed"])
            self.assertEqual(result["nearest_first_runtime_markers"], markers)
            self.assertEqual(result["nearest_first_total_refs_selected"], selected)
            self.assertEqual(result["nearest_first_total_refs_examined"], examined)
            self.assertEqual(result["nearest_first_total_refs_unvisited"], unvisited)
            self.assertEqual(result["nearest_first_total_map_nodes_released"], selected)
            self.assertEqual(result["nearest_first_early_exit_markers"], early)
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

    def test_runner_proves_conservation_and_safe_early_exit(self) -> None:
        self.assertIn("$examined + $unvisited -eq $selected", self.runner)
        self.assertIn("$selected -eq $released", self.runner)
        self.assertIn("$accepted -eq $budget -and $unvisited -gt 0", self.runner)
        self.assertIn("bounded_reference_collection_gate_passed", self.runner)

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
        self.assertEqual(package["version"], "02.14")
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
                / "artifacts/updates/wp1201-v2.14-nearest-first-realization-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 403)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 466)


if __name__ == "__main__":
    unittest.main()
