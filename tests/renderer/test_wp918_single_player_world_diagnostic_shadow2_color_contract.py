from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp918SinglePlayerWorldDiagnosticShadow2ColorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(encoding="utf-8")
        cls.vertex = (ROOT / "platform/ps3/rsx/shaders/diagnostic_world_shadow2_vertex_color.vcg").read_text(encoding="utf-8")
        cls.runner = (ROOT / "scripts/run-owned-goty-single-player-world-diagnostic-shadow2-color-rpcs3-wp918.ps1").read_text(encoding="utf-8-sig")
        cls.stage = (ROOT / "tools/stage_owned_goty_single_player_world_diagnostic_shadow2_color_rpcs3_wp918.py").read_text(encoding="utf-8")

    def test_vertex_adds_only_third_shadow_output(self) -> None:
        self.assertIn("diagnostic_world_shadow2_vertex_color.vcg", self.cmake)
        for line in (
            "float4 position : POSITION", "float3 normal : NORMAL",
            "float2 texcoord : TEXCOORD0", "float4 vertexColor : COLOR0",
            "out float3 viewPositionOut : TEXCOORD1",
            "out float4 shadowCoord0 : TEXCOORD2",
            "out float4 shadowCoord1 : TEXCOORD3",
            "out float4 shadowCoord2 : TEXCOORD4",
            "out float4 lightingOut : COLOR0",
            "shadowCoord2 = mul(shadowMatrix2, position)", "saturate(normal.z)",
        ):
            self.assertIn(line, self.vertex)
        self.assertNotIn("COLOR1", self.vertex)

    def test_backend_reflects_three_shadow_matrices_and_binds_inputs(self) -> None:
        self.assertIn("packet.diagnosticWorldShadow2VertexColor", self.rsx)
        for index in range(3):
            self.assertIn(f"mDiagnosticWorldShadow2VertexColorShadowMatrix{index}", self.rsx)
            self.assertIn(f"packet.shadowMatrices[{index}].data()", self.rsx)
        self.assertIn("mDiagnosticWorldShadow2VertexColorPositionAttribute->index", self.rsx)
        for expected in ("mPositionAttribute", "mNormalAttribute", "mTexcoordAttribute", "mColorAttribute"):
            self.assertIn(f"== {expected}->index", self.rsx)

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn("outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0", self.runner)
        self.assertIn("shadow_outputs=3", self.runner)
        self.assertIn("visible_with_worldlit_shadow2_vertex_color", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("wp917_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp917.SENTINELS", self.stage)
        self.assertIn("wp918-single-player-world-diagnostic-shadow2-color.enabled", self.stage)
        self.assertIn('"shadow_coordinate_output_count_required": 3', self.stage)
        self.assertIn('"secondary_color_output_required": False', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
