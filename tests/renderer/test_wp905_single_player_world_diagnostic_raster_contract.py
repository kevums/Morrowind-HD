from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp905SinglePlayerWorldDiagnosticRasterContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-raster-rpcs3-wp905.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_raster_rpcs3_wp905.py"
        ).read_text(encoding="utf-8")

    def test_bridge_has_separate_full_raster_override(self) -> None:
        self.assertIn("wp905-single-player-world-diagnostic-raster.enabled", self.world)
        self.assertIn("mPreserveSinglePlayerWorldDiagnosticRaster", self.world)
        self.assertIn("preserveSinglePlayerWorldRaster", self.world)
        self.assertIn("!fileExists(SinglePlayerWorldDiagnosticRasterSentinelPath)", self.world)

    def test_runner_requires_zero_preserved_raster_and_diagnostic_visibility(self) -> None:
        self.assertIn("run-owned-goty-single-player-world-diagnostic-rpcs3-wp904.ps1", self.runner)
        self.assertIn("Groups['raster'].Value -eq 0", self.runner)
        self.assertIn("wp905_expected_depth_probe_bypass", self.runner)
        self.assertIn("native_world_readback_depth_different_pixels -eq 0", self.runner)
        self.assertIn("-and -not [bool]$result.wp800_gate_passed", self.runner)
        self.assertIn(
            "visible_with_diagnostic_single_player_material_and_raster", self.runner
        )
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("wp904_gate_passed = $false", self.runner)

    def test_stage_is_owner_only_three_sentinel_diagnostic(self) -> None:
        self.assertIn("wp903-single-player-world-ab.enabled", self.stage)
        self.assertIn("wp904-single-player-world-diagnostic-material.enabled", self.stage)
        self.assertIn("wp905-single-player-world-diagnostic-raster.enabled", self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
