import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


class Wp1063SinglePlayerFootprintContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = (
            ROOT / "tools/stage_owned_goty_single_player_footprint_wp1063.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-single-player-footprint-rpcs3-wp1063.ps1"
        ).read_text(encoding="utf-8")
        cls.packager = (
            ROOT / "scripts/package-openmw-diagnostic-nativepack-wp1063.sh"
        ).read_text(encoding="utf-8")
        cls.configure = (
            ROOT / "scripts/configure-openmw-single-player-first-wp1063.sh"
        ).read_text(encoding="utf-8")

    def test_stage_is_single_player_only_and_preserves_full_content(self):
        self.assertIn('"single_player_first_image": True', self.stage)
        self.assertIn('"tes3mp_session_layer_compiled": False', self.stage)
        self.assertIn('"tes3mp_symbols_present": False', self.stage)
        self.assertIn('"world_content_suppressed_for_optimization": False', self.stage)
        self.assertIn('"only_payload_changes_from_wp1062": [EBOOT_PATH.as_posix()]', self.stage)

    def test_blank_exterior_boundary_is_explicit(self):
        self.assertIn('"known_exterior_world_streaming_complete": False', self.stage)
        self.assertIn(
            '"known_exterior_world_blank_beyond_retained_corridor": True',
            self.stage,
        )
        self.assertIn(
            "wp1063_exterior_world_blank_beyond_retained_corridor = $true",
            self.runner,
        )
        self.assertIn(
            "wp1063_single_player_product_gate_passed = $false", self.runner
        )

    def test_loaded_image_delta_is_exact(self):
        self.assertIn('"baseline_loaded_image_bytes": 59072412', self.stage)
        self.assertIn('"optimized_loaded_image_bytes": 57762944', self.stage)
        self.assertIn('"loaded_image_bytes_recovered": 1309468', self.stage)
        self.assertIn("wp1063_loaded_image_bytes_recovered = [int64]1309468", self.runner)

    def test_packager_rejects_multiplayer_and_eager_cache_symbols(self):
        self.assertIn("OpenMWPS3::Tes3mp", self.packager)
        self.assertIn("wp1063LegacyDiagnosticProgramCache", self.packager)
        self.assertIn("traceWp999SkyLeafContract.*programCache", self.packager)
        self.assertIn("traceWp974TerrainBlendBridgeRejection.*DiagnosticProgramCache", self.packager)
        self.assertIn("traceWp977TerrainBlendDeepRejection.*diagnosticProgramCache", self.packager)

    def test_single_player_build_profile_is_reproducible(self):
        self.assertIn("-DOPENMW_PS3_TES3MP_GAME_SHELL=OFF", self.configure)
        self.assertIn(
            "OPENMW_PS3_TES3MP_GAME_SHELL:BOOL=OFF", self.configure
        )

    def test_runner_keeps_emulator_and_hardware_claims_separate(self):
        self.assertIn("wp1063_physical_ps3_claimed = $false", self.runner)
        self.assertIn("physical_ps3_evidence = $false", self.runner)
        self.assertNotIn("package_created = $true", self.runner)


if __name__ == "__main__":
    unittest.main()
