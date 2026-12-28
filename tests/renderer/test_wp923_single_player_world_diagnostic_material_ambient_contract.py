from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp923SinglePlayerWorldDiagnosticMaterialAmbientContractTest(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.rsx = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.cmake = (
            ROOT / "platform/ps3/rsx/CMakeLists.txt"
        ).read_text(encoding="utf-8")
        cls.vertex = (
            ROOT
            / "platform/ps3/rsx/shaders/diagnostic_world_material_ambient_vertex_color.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-material-ambient-rpcs3-wp923.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_material_ambient_rpcs3_wp923.py"
        ).read_text(encoding="utf-8")

    def test_shader_multiplies_material_and_global_ambient(self) -> None:
        self.assertIn("diagnostic_world_material_ambient_vertex_color.vcg", self.cmake)
        self.assertIn("float3 globalAmbient", self.vertex)
        self.assertIn("float4 materialAmbient", self.vertex)
        self.assertIn("materialAmbient.xyz * globalAmbient", self.vertex)
        for output in (
            "TEXCOORD0", "TEXCOORD1", "TEXCOORD2", "TEXCOORD3",
            "TEXCOORD4", "COLOR0", "COLOR1",
        ):
            self.assertIn(output, self.vertex)

    def test_backend_reflects_and_uploads_both_production_constants(self) -> None:
        self.assertIn("packet.diagnosticWorldMaterialAmbientVertexColor", self.rsx)
        self.assertIn('"globalAmbient"', self.rsx)
        self.assertIn('"materialAmbient"', self.rsx)
        self.assertIn("mWorldFrameState.globalAmbient.data()", self.rsx)
        self.assertIn("packet.material.ambient.data()", self.rsx)
        self.assertIn(
            "singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColor",
            self.bridge,
        )

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn(
            "global_ambient=1,0,1 material_ambient=1,0,1", self.runner
        )
        self.assertIn(
            "visible_with_worldlit_material_ambient_vertex_color", self.runner
        )
        self.assertIn(
            "ordinary_single_player_owner_world_visible = $false", self.runner
        )
        self.assertIn("wp922_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp922.SENTINELS", self.stage)
        self.assertIn(
            "wp923-single-player-world-diagnostic-material-ambient.enabled",
            self.stage,
        )
        self.assertIn(
            '"worldlit_material_ambient_register_upload_required": True',
            self.stage,
        )
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
