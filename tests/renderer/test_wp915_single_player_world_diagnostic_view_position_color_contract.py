from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp915SinglePlayerWorldDiagnosticViewPositionColorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        cls.vertex = (
            ROOT
            / "platform/ps3/rsx/shaders/diagnostic_world_view_position_vertex_color.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-view-position-color-rpcs3-wp915.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_view_position_color_rpcs3_wp915.py"
        ).read_text(encoding="utf-8")

    def test_vertex_adds_only_view_position_output(self) -> None:
        self.assertIn("diagnostic_world_view_position_vertex_color.vcg", self.cmake)
        for line in (
            "float4 position : POSITION",
            "float3 normal : NORMAL",
            "float2 texcoord : TEXCOORD0",
            "float4 vertexColor : COLOR0",
            "out float4 clipPosition : POSITION",
            "out float2 diffuseMapUV : TEXCOORD0",
            "out float3 viewPositionOut : TEXCOORD1",
            "out float4 lightingOut : COLOR0",
            "viewPositionOut = mul(modelView, position).xyz",
            "saturate(normal.z)",
        ):
            self.assertIn(line, self.vertex)
        self.assertNotIn("TEXCOORD2", self.vertex)
        self.assertNotIn("COLOR1", self.vertex)

    def test_backend_requires_indices_and_binds_all_inputs(self) -> None:
        self.assertIn("packet.diagnosticWorldViewPositionVertexColor", self.rsx)
        self.assertIn(
            "mDiagnosticWorldViewPositionVertexColorPositionAttribute->index\n"
            "                == mPositionAttribute->index",
            self.rsx,
        )
        self.assertIn("mDiagnosticWorldViewPositionVertexColorNormalAttribute->index", self.rsx)
        self.assertIn("== mNormalAttribute->index", self.rsx)
        self.assertIn("== mTexcoordAttribute->index", self.rsx)
        self.assertIn("== mColorAttribute->index", self.rsx)
        self.assertIn("mDiagnosticWorldViewPositionVertexColorModelView", self.rsx)
        self.assertIn("offsetof(Renderer::NativeWorldVertex, normal)", self.rsx)

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn("outputs=POSITION,TEXCOORD0,TEXCOORD1,COLOR0", self.runner)
        self.assertIn("visible_with_worldlit_view_position_vertex_color", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("wp914_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp914.SENTINELS", self.stage)
        self.assertIn("wp915-single-player-world-diagnostic-view-position-color.enabled", self.stage)
        self.assertIn('"view_position_output_required": True', self.stage)
        self.assertIn('"shadow_coordinate_outputs_required": False', self.stage)
        self.assertIn('"secondary_color_output_required": False', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
