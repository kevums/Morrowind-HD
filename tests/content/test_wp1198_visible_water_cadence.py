import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "a311a99923eedd081ed875a0fdaa66067be3a6605bf1c879b31fd7aace96e590"
MEMORY_FLOOR = 12_582_912


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class VisibleWaterCadenceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT / "overlays/openmw-0.51.0/wp1198-ps3-visible-water-cadence.patch"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-visible-water-cadence-rpcs3-wp1198.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_ps3_visible_water_cadence_hardware_wp1198.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/renderer/wp1198-visible-water-cadence-presets.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = {
            preset: json.loads((ROOT / path / "result.json").read_text(encoding="utf-8-sig"))
            for preset, path in {
                "performance": "reports/runtime/wp1198-performance-visible-water-rpcs3-0001",
                "balanced": "reports/runtime/wp1198-balanced-visible-water-rpcs3-0001",
                "quality": "reports/runtime/wp1198-quality-visible-water-rpcs3-0001",
            }.items()
        }
        cls.stage_root = (
            ROOT
            / "artifacts/diagnostics/wp1198-visible-water-cadence-hardware-save-safe"
        )

    def test_visible_surface_uses_bounded_absolute_time_sampling(self) -> None:
        for source in (
            "class Ps3SimpleWaterTextureController",
            "mFramesUntilSample = mUpdateDivisor - 1",
            "getInputValue(nv) / mDelta",
            "stateset->setTextureAttribute(mTexSlot, mTextures[mSelectedTexture])",
            "OPENMW_PS3_WP1198_VISIBLE_WATER_CADENCE",
            "double_buffer_apply=every_traversal",
        ):
            self.assertIn(source, self.patch)
        self.assertIn("#if defined(__PSL1GHT__)", self.patch)
        self.assertNotIn("new Reflection", self.patch)
        self.assertNotIn("new Refraction", self.patch)

    def test_each_preset_proves_exact_visible_water_cadence(self) -> None:
        expected = {
            "performance": (4, 8, 9459.307, 0, 23_961_600),
            "balanced": (2, 16, 14188.96, 108, 18_980_864),
            "quality": (1, 32, 18918.613, 140, 12_689_408),
        }
        for preset, result in self.runtime.items():
            divisor, samples, view, instances, memory = expected[preset]
            self.assertTrue(result["passed"])
            self.assertEqual(result["eboot_sha256"], EBOOT_SHA256)
            self.assertEqual(result["expected_visible_water_sample_divisor"], divisor)
            self.assertEqual(
                result["expected_visible_water_samples_per_32_traversals"], samples
            )
            self.assertTrue(result["visible_water_cadence_applied_observed"])
            self.assertTrue(result["visible_water_cadence_runtime_observed"])
            self.assertTrue(result["visible_water_texture_apply_every_traversal_observed"])
            self.assertAlmostEqual(result["observed_terrain_view_distance"], view, places=3)
            self.assertEqual(result["total_object_instances_accepted"], instances)
            self.assertEqual(result["minimum_available_bytes"], memory)
            self.assertGreaterEqual(memory, MEMORY_FLOOR)
            self.assertEqual(result["terrain_base_resource_submitted"], 9)
            self.assertTrue(result["ps3_controller_ui_observed"])
            self.assertTrue(result["pregame_record_restored"])
            self.assertEqual(result["cell_enomem_lines"], 0)
            self.assertEqual(result["fatal_lines"], 0)

    def test_runner_gates_every_frame_application_and_absolute_time(self) -> None:
        self.assertIn("samples=$expectedSamples", self.runner)
        self.assertIn("texture_applies=32 frames=32 absolute_time=1", self.runner)
        self.assertIn("$baseExitCode -eq 0", self.runner)
        self.assertIn("$fatalLines.Count -eq 0", self.runner)

    def test_hardware_update_is_verified_and_save_safe(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), package["sha256"])
        self.assertEqual(package["version"], "02.11")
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
                / "artifacts/updates/wp1198-v2.11-visible-water-cadence-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 400)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 463)


if __name__ == "__main__":
    unittest.main()
