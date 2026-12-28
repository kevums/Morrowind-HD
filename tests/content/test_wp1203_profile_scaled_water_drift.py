import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
EBOOT_SHA256 = "d8016b0c193022b423d688e2530fde033b816ba81cfff3f9f49f552459ee01e3"
MEMORY_FLOOR = 12_582_912


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class ProfileScaledWaterDriftContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.patch = (
            ROOT / "overlays/openmw-0.51.0/wp1203-ps3-profile-scaled-water-drift.patch"
        ).read_text(encoding="utf-8")
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgRenderLeafBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-ps3-profile-scaled-water-drift-rpcs3-wp1203.ps1"
        ).read_text(encoding="utf-8")
        cls.base_runner = (
            ROOT / "scripts/run-ps3-coarse-candidate-refill-rpcs3-wp1202.ps1"
        ).read_text(encoding="utf-8")
        cls.stager = (
            ROOT / "tools/stage_ps3_profile_scaled_water_drift_hardware_wp1203.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT / "reports/renderer/wp1203-profile-scaled-water-drift-presets.json"
            ).read_text(encoding="utf-8")
        )
        cls.runtime = {
            preset: json.loads((ROOT / path / "result.json").read_text(encoding="utf-8-sig"))
            for preset, path in {
                "performance": "reports/runtime/wp1203-performance-water-drift-rpcs3-0001",
                "balanced": "reports/runtime/wp1203-balanced-water-drift-rpcs3-0001",
                "quality": "reports/runtime/wp1203-quality-water-drift-rpcs3-0001",
            }.items()
        }
        cls.stage_root = (
            ROOT / "artifacts/diagnostics/wp1203-profile-scaled-water-drift-hardware-save-safe"
        )

    def test_patch_adds_bounded_absolute_time_uv_drift(self) -> None:
        for source in (
            "Ps3WaterDriftUSpeed = 3.f / 256.f",
            "Ps3WaterDriftVSpeed = 2.f / 256.f",
            "osg::TexMat",
            "mTextureMatrixApplyCount",
            "OPENMW_PS3_WP1203_PROFILE_SCALED_WATER_DRIFT",
            "quality_divisor=1 balanced_divisor=2 performance_divisor=4",
            "extra_textures=0 extra_geometry=0",
            "extra_draws=0 rtt=0",
        ):
            self.assertIn(source, self.patch)
        self.assertIn("OPENMW_PS3_WP1203_WATER_UV_DRIFT_NATIVE", self.bridge)
        self.assertIn("packet_path=native_world", self.bridge)

    def test_all_presets_reach_native_water_and_preserve_scene_coverage(self) -> None:
        expected = {
            "performance": (4, 8, 0, 9459.307, 24_879_104),
            "balanced": (2, 16, 108, 14188.96, 20_291_584),
            "quality": (1, 32, 144, 18918.613, 13_213_696),
        }
        for preset, result in self.runtime.items():
            divisor, samples, instances, view, memory = expected[preset]
            self.assertTrue(result["passed"])
            self.assertEqual(result["eboot_sha256"], EBOOT_SHA256)
            self.assertTrue(result["water_uv_drift_policy_observed"])
            self.assertTrue(result["water_uv_drift_controller_observed"])
            self.assertTrue(result["water_uv_drift_native_packet_observed"])
            self.assertEqual(result["water_uv_drift_observed_divisor"], divisor)
            self.assertEqual(result["water_uv_drift_observed_samples"], samples)
            self.assertEqual(result["water_uv_drift_observed_traversals"], 32)
            self.assertEqual(result["water_uv_drift_texture_matrix_applies"], 32)
            self.assertGreater(result["water_uv_drift_native_u_offset"], 0.0)
            self.assertGreater(result["water_uv_drift_native_v_offset"], 0.0)
            self.assertEqual(result["water_uv_drift_extra_textures"], 0)
            self.assertEqual(result["water_uv_drift_extra_geometry"], 0)
            self.assertEqual(result["water_uv_drift_extra_draws"], 0)
            self.assertEqual(result["water_uv_drift_rtt_targets"], 0)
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

    def test_runner_identity_is_reusable_without_weakening_wp1202_defaults(self) -> None:
        for source in (
            "ExpectedEbootSha256",
            "ExpectedStageWorkPackage",
            "RunnerWorkPackage",
            "ResultWorkPackagePrefix",
        ):
            self.assertIn(source, self.base_runner)
        self.assertIn("WP-1202-COARSE-CANDIDATE-REFILL-CANDIDATE", self.base_runner)
        self.assertIn("$observedMatrixApplies -eq $observedTraversals", self.runner)
        self.assertIn("ps3_controller_ui_observed", self.runner)

    def test_ui_remains_playstation(self) -> None:
        ui = self.report["controller_ui"]
        self.assertEqual(ui["presentation"], "playstation")
        self.assertEqual(ui["face_glyphs"], ["cross", "circle", "square", "triangle"])
        self.assertFalse(ui["legacy_xbox_presentation"])
        self.assertTrue(ui["rpcs3_runtime_resolved_all_presets"])

    def test_hardware_update_is_verified_and_save_safe(self) -> None:
        package = self.report["hardware_package"]
        package_path = ROOT / package["path"]
        self.assertTrue(package_path.is_file())
        self.assertEqual(package_path.stat().st_size, package["bytes"])
        self.assertEqual(sha256_file(package_path), package["sha256"])
        self.assertEqual(package["version"], "02.16")
        self.assertEqual(package["title_id"], "OMWP00010")
        self.assertIn("bethesda_game_data_included", self.stager)
        stage_result = json.loads((self.stage_root / "result.json").read_text(encoding="utf-8"))
        self.assertTrue(stage_result["water_uv_native_packet_observed_all_presets"])
        self.assertEqual(stage_result["water_uv_extra_draws"], 0)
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
                / "artifacts/updates/wp1203-v2.16-profile-scaled-water-drift-save-safe/PACKAGE-VERIFICATION.json"
            ).read_text(encoding="utf-8")
        )
        self.assertTrue(verification["verified"])
        self.assertEqual(verification["files"], 405)
        self.assertEqual(verification["directories"], 63)
        self.assertEqual(verification["items"], 468)


if __name__ == "__main__":
    unittest.main()
