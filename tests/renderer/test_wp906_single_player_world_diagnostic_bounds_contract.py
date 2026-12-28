from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp906SinglePlayerWorldDiagnosticBoundsContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.resource = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-bounds-rpcs3-wp906.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_bounds_rpcs3_wp906.py"
        ).read_text(encoding="utf-8")

    def test_bridge_has_bounded_real_geometry_transform(self) -> None:
        self.assertIn("wp906-single-player-world-diagnostic-bounds.enabled", self.world)
        self.assertIn("applySinglePlayerWorldDiagnosticBounds", self.world)
        self.assertIn("draw.modelView.fill(0.f)", self.world)
        self.assertIn("draw.projection = {", self.world)
        self.assertIn("draw.frameState.globalAmbient = { 1.f, 0.f, 1.f, 1.f }", self.world)
        self.assertIn("singlePlayerWorldDiagnosticBoundsVerticesSubmitted", self.resource)

    def test_runner_requires_transform_and_real_geometry_proof(self) -> None:
        self.assertIn("run-owned-goty-single-player-world-diagnostic-raster-rpcs3-wp905.ps1", self.runner)
        self.assertIn("Groups['transformed'].Value -eq", self.runner)
        self.assertIn("Groups['indexed'].Value -gt 0", self.runner)
        self.assertIn("Groups['vertices'].Value -ge 3", self.runner)
        self.assertIn("visible_with_diagnostic_single_player_bounds_transform", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("wp905_gate_passed = $false", self.runner)

    def test_stage_is_owner_only_four_sentinel_diagnostic(self) -> None:
        self.assertIn("wp903-single-player-world-ab.enabled", self.stage)
        self.assertIn("wp904-single-player-world-diagnostic-material.enabled", self.stage)
        self.assertIn("wp905-single-player-world-diagnostic-raster.enabled", self.stage)
        self.assertIn("wp906-single-player-world-diagnostic-bounds.enabled", self.stage)
        self.assertIn('"real_geometry_required": True', self.stage)
        self.assertIn('"real_topology_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
