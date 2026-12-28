import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "8e14ce5179e638bf0d2b54e4cb01e4d229e0248a10d81ef9f43f6f22f3f44357"
MEMORY_FLOOR = 12_582_912


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class BoundedNearestSelectionContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT
            / "overlays/openmw-0.51.0/wp1199-ps3-bounded-nearest-selection.patch"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-bounded-nearest-selection-rpcs3-wp1199.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_ps3_bounded_nearest_selection_hardware_wp1199.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1199-bounded-nearest-selection-presets.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = {
            preset: json.loads((ROOT / path / "result.json").read_text(encoding="utf-8-sig"))
            for preset, path in {
                "performance": "reports/runtime/wp1199-performance-nearest-selection-rpcs3-0001",
                "balanced": "reports/runtime/wp1199-balanced-nearest-selection-rpcs3-0001",
                "quality": "reports/runtime/wp1199-quality-nearest-selection-rpcs3-0001",
            }.items()
        }
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1199-bounded-nearest-selection-hardware-save-safe"
        )

    def test_selector_is_bounded_and_preserves_the_exact_rank_order(self) -> None:
        for source in (
            "nearest.reserve(ps3Budget.mCandidateRefs)",
            "std::push_heap(nearest.begin(), nearest.end(), rankLess)",
            "std::pop_heap(nearest.begin(), nearest.end(), rankLess)",
            "else if (rankLess(ranked, nearest.front()))",
            "return left.second < right.second",
            "nearest_set=exact",
            "coverage_reduced=0",
        ):
            self.assertIn(source, self.patch)
        self.assertNotIn("+            byDistance.reserve(refs.size())", self.patch)
        self.assertNotIn("return { 40,", self.patch)

    def test_runtime_preserves_coverage_and_bounds_workspace(self) -> None:
        expected = {
            "performance": (0, 0, 0, 9459.307, 0, 22_126_592),
            "balanced": (8, 420, 13_992, 14188.96, 108, 20_029_440),
            "quality": (13, 1821, 58_536, 18918.613, 140, 13_082_624),
        }
        for preset, result in self.runtime.items():
            markers, refs, avoided, view, instances, memory = expected[preset]
            self.assertTrue(result["passed"])
            self.assertEqual(result["eboot_sha256"], EBOOT_SHA256)
            self.assertTrue(result["nearest_selection_policy_observed"])
            self.assertEqual(result["nearest_selection_runtime_markers"], markers)
            self.assertEqual(result["nearest_selection_maximum_collected_refs"], refs)
            self.assertEqual(result["nearest_selection_total_workspace_bytes_avoided"], avoided)
            self.assertLessEqual(result["nearest_selection_maximum_workspace_capacity"], 48)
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

    def test_runner_requires_unchanged_instances_and_positive_avoidance(self) -> None:
        self.assertIn("$capacity -le $budget", self.runner)
        self.assertIn("$avoided -gt 0", self.runner)
        self.assertIn("Balanced = 108; Quality = 140", self.runner)
        self.assertIn("paged_object_coverage_preserved", self.runner)

    def test_hardware_update_is_verified_and_save_safe(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), package["sha256"])
        self.assertEqual(package["version"], "02.12")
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
                / "artifacts/updates/wp1199-v2.12-bounded-nearest-selection-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 401)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 464)


if __name__ == "__main__":
    unittest.main()
