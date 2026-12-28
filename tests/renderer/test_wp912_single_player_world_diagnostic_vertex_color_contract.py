from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp912SinglePlayerWorldDiagnosticVertexColorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(encoding="utf-8")
        cls.resource = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(encoding="utf-8")
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(encoding="utf-8")
        cls.vertex = (ROOT / "platform/ps3/rsx/shaders/diagnostic_world_position_vertex_color.vcg").read_text(encoding="utf-8")
        cls.runner = (ROOT / "scripts/run-owned-goty-single-player-world-diagnostic-vertex-color-rpcs3-wp912.ps1").read_text(encoding="utf-8-sig")
        cls.stage = (ROOT / "tools/stage_owned_goty_single_player_world_diagnostic_vertex_color_rpcs3_wp912.py").read_text(encoding="utf-8")

    def test_vertex_passes_bound_color0_through_magenta_mask(self) -> None:
        self.assertIn("diagnostic_world_position_vertex_color.vcg", self.cmake)
        self.assertIn("float4 vertexColor : COLOR0", self.vertex)
        self.assertIn("out float4 lightingOut : COLOR0", self.vertex)
        self.assertIn("vertexColor * float4(1.0, 0.0, 1.0, 1.0)", self.vertex)
        self.assertNotIn("globalAmbient", self.vertex)
        self.assertNotIn("materialEmission", self.vertex)

    def test_backend_binds_known_white_vertex_color_and_ui_fragment(self) -> None:
        self.assertIn("ensureDiagnosticTriangle", self.resource)
        self.assertIn("packet.diagnosticWorldPositionVertexColor", self.rsx)
        self.assertIn("mDiagnosticWorldPositionVertexColorColorAttribute", self.rsx)
        self.assertIn("offsetof(Renderer::NativeWorldVertex, color)", self.rsx)
        self.assertIn("bindTexture(mUiDiffuseSampler", self.rsx)
        self.assertIn("wp912-single-player-world-diagnostic-vertex-color.enabled", self.world)

    def test_runner_and_stage_preserve_evidence_boundaries(self) -> None:
        self.assertIn("vertex_program=diagnostic_world_position_vertex_color", self.runner)
        self.assertIn("input_color=white", self.runner)
        self.assertIn("output_mask=magenta texture=white passed=1", self.runner)
        self.assertIn("visible_with_world_position_vertex_color", self.runner)
        self.assertIn("world_position_vertex_color_rasterized_black", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("**stage_wp911.SENTINELS", self.stage)
        self.assertIn("wp912-single-player-world-diagnostic-vertex-color.enabled", self.stage)
        self.assertIn('"known_white_vertex_color_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
