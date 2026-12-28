from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp907SinglePlayerWorldDiagnosticTriangleContractTest(unittest.TestCase):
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
            / "scripts/run-owned-goty-single-player-world-diagnostic-triangle-rpcs3-wp907.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_triangle_rpcs3_wp907.py"
        ).read_text(encoding="utf-8")

    def test_resource_sink_owns_one_known_indexed_triangle(self) -> None:
        self.assertIn("ensureDiagnosticTriangle", self.resource)
        self.assertIn("-0.25f, -0.22f, 0.f, 1.f", self.resource)
        self.assertIn("0.f, 0.28f, 0.f, 1.f", self.resource)
        self.assertIn("Indices { 0, 1, 2 }", self.resource)
        self.assertIn("singlePlayerWorldDiagnosticTriangleUploads", self.resource)
        self.assertIn("wp907-single-player-world-diagnostic-triangle.enabled", self.world)

    def test_runner_requires_exact_triangle_proof_and_visibility(self) -> None:
        self.assertIn("run-owned-goty-single-player-world-diagnostic-bounds-rpcs3-wp906.ps1", self.runner)
        self.assertIn("Groups['submitted'].Value -eq", self.runner)
        self.assertIn("Groups['uploads'].Value -eq 1", self.runner)
        self.assertIn("Groups['vertices'].Value -eq 3", self.runner)
        self.assertIn("Groups['elements'].Value -eq 3", self.runner)
        self.assertIn("Groups['indexed'].Value -eq 1", self.runner)
        self.assertIn("visible_with_known_single_player_diagnostic_triangle", self.runner)
        self.assertIn("known_single_player_diagnostic_triangle_rasterized_black", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)

    def test_stage_is_owner_only_five_sentinel_diagnostic(self) -> None:
        for work_package in range(903, 908):
            self.assertIn(f"wp{work_package}-single-player-world", self.stage)
        self.assertIn('"known_native_triangle_required": True', self.stage)
        self.assertIn('"real_geometry_required": False', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
