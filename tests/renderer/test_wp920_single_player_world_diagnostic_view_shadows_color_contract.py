from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp920SinglePlayerWorldDiagnosticViewShadowsColorContractTest(
    unittest.TestCase
):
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
            / "platform/ps3/rsx/shaders/diagnostic_world_view_shadows_vertex_color.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-view-shadows-color-rpcs3-wp920.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_view_shadows_color_rpcs3_wp920.py"
        ).read_text(encoding="utf-8")

    def test_vertex_changes_only_shadow_value_space_from_wp919(self) -> None:
        self.assertIn("diagnostic_world_view_shadows_vertex_color.vcg", self.cmake)
        for line in (
            "float4 viewPosition = mul(modelView, position)",
            "viewPositionOut = viewPosition.xyz",
            "shadowCoord0 = mul(shadowMatrix0, viewPosition)",
            "shadowCoord1 = mul(shadowMatrix1, viewPosition)",
            "shadowCoord2 = mul(shadowMatrix2, viewPosition)",
            "out float4 specularOut : COLOR1",
            "saturate(normal.z)",
            "specularOut = float4(normal, 0.0)",
        ):
            self.assertIn(line, self.vertex)

    def test_backend_reflects_view_shadows_program_and_exact_inputs(self) -> None:
        self.assertIn("packet.diagnosticWorldViewShadowsVertexColor", self.rsx)
        self.assertIn("mDiagnosticWorldViewShadowsVertexColorVertexProgram", self.rsx)
        for expected in (
            "mPositionAttribute",
            "mNormalAttribute",
            "mTexcoordAttribute",
            "mColorAttribute",
        ):
            self.assertIn(f"== {expected}->index", self.rsx)

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn("shadow_space=view", self.runner)
        self.assertIn("visible_with_worldlit_view_shadows_vertex_color", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("wp919_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp919.SENTINELS", self.stage)
        self.assertIn(
            "wp920-single-player-world-diagnostic-view-shadows-color.enabled",
            self.stage,
        )
        self.assertIn('"shadow_coordinate_space_required": "view"', self.stage)
        self.assertIn('"production_shadow_expression_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
