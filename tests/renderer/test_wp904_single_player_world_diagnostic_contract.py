from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp904SinglePlayerWorldDiagnosticContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-single-player-world-diagnostic-rpcs3-wp904.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT / "tools/stage_owned_goty_single_player_world_diagnostic_rpcs3_wp904.py"
        ).read_text(encoding="utf-8")

    def test_world_bridge_uses_diagnostic_material_with_real_raster(self) -> None:
        self.assertIn("wp904-single-player-world-diagnostic-material.enabled", self.world)
        self.assertIn("mHighlightSinglePlayerWorld", self.world)
        self.assertIn("|| mHighlightSinglePlayerWorld", self.world)
        self.assertIn("= mHighlightSinglePlayerWorld", self.world)
        self.assertIn("DIAGNOSTIC_MATERIAL schema=1", self.world)
        self.assertIn("source_texture_preserved=%u", self.world)

    def test_runner_reuses_stable_ab_but_never_claims_ordinary_visibility(self) -> None:
        self.assertIn("run-owned-goty-single-player-world-ab-rpcs3-wp903.ps1", self.runner)
        self.assertIn("single_player_world_diagnostic_controls_passed", self.runner)
        self.assertIn("visible_with_diagnostic_single_player_material", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("wp903_gate_passed = $false", self.runner)

    def test_stage_is_owner_only_single_player_rpc3_diagnostic(self) -> None:
        self.assertIn("wp903-single-player-world-ab.enabled", self.stage)
        self.assertIn("wp904-single-player-world-diagnostic-material.enabled", self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)
        self.assertIn('"distributable": False', self.stage)


if __name__ == "__main__":
    unittest.main()
