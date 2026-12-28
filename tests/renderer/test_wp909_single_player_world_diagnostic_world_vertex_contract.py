from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp909SinglePlayerWorldDiagnosticWorldVertexContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(encoding="utf-8")
        cls.resource = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(encoding="utf-8")
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(encoding="utf-8")
        cls.fragment = (ROOT / "platform/ps3/rsx/shaders/diagnostic_constant_magenta.fcg").read_text(encoding="utf-8")
        cls.runner = (ROOT / "scripts/run-owned-goty-single-player-world-diagnostic-world-vertex-rpcs3-wp909.ps1").read_text(encoding="utf-8-sig")
        cls.stage = (ROOT / "tools/stage_owned_goty_single_player_world_diagnostic_world_vertex_rpcs3_wp909.py").read_text(encoding="utf-8")

    def test_worldlit_vertex_path_uses_constant_magenta_fragment_on_world_target(self) -> None:
        self.assertIn("ensureDiagnosticTriangle", self.resource)
        self.assertIn("packet.diagnosticWorldVertexConstantFragment", self.rsx)
        self.assertIn("mVertexProgram", self.rsx)
        self.assertIn("mDiagnosticConstantMagentaFragmentProgram", self.rsx)
        self.assertIn("!packet.diagnosticWorldVertexConstantFragment", self.rsx)
        self.assertIn("acceptDraw(packet.program)", self.rsx)
        self.assertIn("diagnostic_constant_magenta.fcg", self.cmake)
        self.assertIn("float4(1.0, 0.0, 1.0, 1.0)", self.fragment)
        self.assertIn("wp909-single-player-world-diagnostic-world-vertex.enabled", self.world)

    def test_runner_requires_exact_world_vertex_proof_and_magenta_visibility(self) -> None:
        self.assertIn("run-owned-goty-single-player-world-diagnostic-unlit-rpcs3-wp908.ps1", self.runner)
        self.assertIn("vertex_program=world_lit fragment_program=constant_magenta passed=1", self.runner)
        self.assertIn("Groups['uploads'].Value -eq 1", self.runner)
        self.assertIn("visible_with_worldlit_vertex_constant_fragment", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)

    def test_stage_is_owner_only_seven_sentinel_diagnostic(self) -> None:
        for work_package in range(903, 910):
            self.assertIn(f"wp{work_package}-single-player-world", self.stage)
        self.assertIn('"world_lit_vertex_shader_required": True', self.stage)
        self.assertIn('"world_lit_fragment_shader_required": False', self.stage)
        self.assertIn('"constant_magenta_fragment_required": True', self.stage)
        self.assertIn('"same_native_world_target_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
