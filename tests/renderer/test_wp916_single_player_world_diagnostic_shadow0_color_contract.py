from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp916SinglePlayerWorldDiagnosticShadow0ColorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(encoding="utf-8")
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(encoding="utf-8")
        cls.vertex = (ROOT / "platform/ps3/rsx/shaders/diagnostic_world_shadow0_vertex_color.vcg").read_text(encoding="utf-8")
        cls.runner = (ROOT / "scripts/run-owned-goty-single-player-world-diagnostic-shadow0-color-rpcs3-wp916.ps1").read_text(encoding="utf-8-sig")
        cls.stage = (ROOT / "tools/stage_owned_goty_single_player_world_diagnostic_shadow0_color_rpcs3_wp916.py").read_text(encoding="utf-8")

    def test_vertex_adds_only_first_shadow_output(self) -> None:
        self.assertIn("diagnostic_world_shadow0_vertex_color.vcg", self.cmake)
        for line in (
            "float4 position : POSITION",
            "float3 normal : NORMAL",
            "float2 texcoord : TEXCOORD0",
            "float4 vertexColor : COLOR0",
            "out float3 viewPositionOut : TEXCOORD1",
            "out float4 shadowCoord0 : TEXCOORD2",
            "out float4 lightingOut : COLOR0",
            "shadowCoord0 = mul(shadowMatrix0, position)",
            "saturate(normal.z)",
        ):
            self.assertIn(line, self.vertex)
        self.assertNotIn("TEXCOORD3", self.vertex)
        self.assertNotIn("COLOR1", self.vertex)

    def test_backend_reflects_shadow_matrix_and_binds_inputs(self) -> None:
        self.assertIn("packet.diagnosticWorldShadow0VertexColor", self.rsx)
        self.assertIn("mDiagnosticWorldShadow0VertexColorShadowMatrix0", self.rsx)
        self.assertIn("packet.shadowMatrices[0].data()", self.rsx)
        self.assertIn("mDiagnosticWorldShadow0VertexColorPositionAttribute->index", self.rsx)
        self.assertIn("== mPositionAttribute->index", self.rsx)
        self.assertIn("== mNormalAttribute->index", self.rsx)
        self.assertIn("== mTexcoordAttribute->index", self.rsx)
        self.assertIn("== mColorAttribute->index", self.rsx)

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn("outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,COLOR0", self.runner)
        self.assertIn("shadow_outputs=1", self.runner)
        self.assertIn("visible_with_worldlit_shadow0_vertex_color", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("wp915_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp915.SENTINELS", self.stage)
        self.assertIn("wp916-single-player-world-diagnostic-shadow0-color.enabled", self.stage)
        self.assertIn('"shadow_coordinate_output_count_required": 1', self.stage)
        self.assertIn('"secondary_color_output_required": False', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
