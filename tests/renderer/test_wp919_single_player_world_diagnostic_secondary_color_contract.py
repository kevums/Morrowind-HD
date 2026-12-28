from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp919SinglePlayerWorldDiagnosticSecondaryColorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        cls.vertex = (
            ROOT
            / "platform/ps3/rsx/shaders/diagnostic_world_secondary_vertex_color.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-secondary-color-rpcs3-wp919.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_secondary_color_rpcs3_wp919.py"
        ).read_text(encoding="utf-8")

    def test_vertex_adds_only_secondary_color_to_wp918_outputs(self) -> None:
        self.assertIn("diagnostic_world_secondary_vertex_color.vcg", self.cmake)
        for line in (
            "float4 position : POSITION",
            "float3 normal : NORMAL",
            "float2 texcoord : TEXCOORD0",
            "float4 vertexColor : COLOR0",
            "out float3 viewPositionOut : TEXCOORD1",
            "out float4 shadowCoord0 : TEXCOORD2",
            "out float4 shadowCoord1 : TEXCOORD3",
            "out float4 shadowCoord2 : TEXCOORD4",
            "out float4 lightingOut : COLOR0",
            "out float4 specularOut : COLOR1",
            "shadowCoord2 = mul(shadowMatrix2, position)",
            "saturate(normal.z)",
            "specularOut = float4(normal, 0.0)",
        ):
            self.assertIn(line, self.vertex)

    def test_backend_reflects_secondary_color_and_binds_inputs(self) -> None:
        self.assertIn("packet.diagnosticWorldSecondaryVertexColor", self.rsx)
        self.assertIn("mDiagnosticWorldSecondaryVertexColorVertexProgram", self.rsx)
        for expected in (
            "mPositionAttribute",
            "mNormalAttribute",
            "mTexcoordAttribute",
            "mColorAttribute",
        ):
            self.assertIn(f"== {expected}->index", self.rsx)

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn(
            "outputs=POSITION,TEXCOORD0,TEXCOORD1,TEXCOORD2,TEXCOORD3,TEXCOORD4,COLOR0,COLOR1",
            self.runner,
        )
        self.assertIn("secondary_color=normal", self.runner)
        self.assertIn("visible_with_worldlit_secondary_vertex_color", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible=$false", self.runner)
        self.assertIn('"physical_hardware_target": False', self.stage)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp918.SENTINELS", self.stage)
        self.assertIn(
            "wp919-single-player-world-diagnostic-secondary-color.enabled",
            self.stage,
        )
        self.assertIn('"secondary_color_output_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
