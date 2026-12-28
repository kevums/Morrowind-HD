from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp911SinglePlayerWorldDiagnosticColor0ContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(encoding="utf-8")
        cls.resource = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(encoding="utf-8")
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(encoding="utf-8")
        cls.vertex = (ROOT / "platform/ps3/rsx/shaders/diagnostic_world_position_constant_color.vcg").read_text(encoding="utf-8")
        cls.ui_fragment = (ROOT / "platform/ps3/shader_pack/sources/ui_textured.fcg").read_text(encoding="utf-8")
        cls.runner = (ROOT / "scripts/run-owned-goty-single-player-world-diagnostic-color0-rpcs3-wp911.ps1").read_text(encoding="utf-8-sig")
        cls.stage = (ROOT / "tools/stage_owned_goty_single_player_world_diagnostic_color0_rpcs3_wp911.py").read_text(encoding="utf-8")

    def test_vertex_keeps_world_position_and_writes_constant_color0(self) -> None:
        self.assertIn("diagnostic_world_position_constant_color.vcg", self.cmake)
        self.assertIn("mul(modelViewProjection, position)", self.vertex)
        self.assertIn("out float4 lightingOut : COLOR0", self.vertex)
        self.assertIn("lightingOut = float4(1.0, 0.0, 1.0, 1.0)", self.vertex)
        self.assertNotIn("globalAmbient", self.vertex)
        self.assertNotIn("materialEmission", self.vertex)
        self.assertIn("float4 passColor : COLOR0", self.ui_fragment)

    def test_backend_uses_diagnostic_vertex_ui_fragment_and_white_texture(self) -> None:
        self.assertIn("ensureDiagnosticTriangle", self.resource)
        self.assertIn("packet.diagnosticWorldPositionConstantColor", self.rsx)
        self.assertIn("mDiagnosticWorldPositionConstantColorVertexProgram", self.rsx)
        self.assertIn("mDiagnosticWorldPositionConstantColorModelViewProjection", self.rsx)
        self.assertIn("mUiFragmentProgram", self.rsx)
        self.assertIn("bindTexture(mUiDiffuseSampler", self.rsx)
        self.assertIn("wp911-single-player-world-diagnostic-color0.enabled", self.world)

    def test_runner_and_stage_preserve_evidence_boundaries(self) -> None:
        self.assertIn("vertex_program=diagnostic_world_position_constant_color", self.runner)
        self.assertIn("color=magenta texture=white passed=1", self.runner)
        self.assertIn("visible_with_constant_color0_world_position", self.runner)
        self.assertIn("constant_color0_world_position_rasterized_black", self.runner)
        self.assertIn("$rasterized = $visible -or $rasterizedBlack", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("**stage_wp910.SENTINELS", self.stage)
        self.assertIn("wp911-single-player-world-diagnostic-color0.enabled", self.stage)
        self.assertIn('"world_lit_vertex_shader_required": False', self.stage)
        self.assertIn('"constant_magenta_color0_vertex_output_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
