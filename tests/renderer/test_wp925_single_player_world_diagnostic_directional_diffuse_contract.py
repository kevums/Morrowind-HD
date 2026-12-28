from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp925SinglePlayerWorldDiagnosticDirectionalDiffuseContractTest(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = (
            ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp"
        ).read_text(encoding="utf-8")
        cls.sink = (
            ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp"
        ).read_text(encoding="utf-8")
        cls.rsx = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp"
        ).read_text(encoding="utf-8")
        cls.cmake = (
            ROOT / "platform/ps3/rsx/CMakeLists.txt"
        ).read_text(encoding="utf-8")
        cls.vertex = (
            ROOT
            / "platform/ps3/rsx/shaders/diagnostic_world_directional_diffuse_vertex_color.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-directional-diffuse-rpcs3-wp925.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_directional_diffuse_rpcs3_wp925.py"
        ).read_text(encoding="utf-8")

    def test_shader_adds_the_production_directional_diffuse_term(self) -> None:
        self.assertIn(
            "diagnostic_world_directional_diffuse_vertex_color.vcg", self.cmake
        )
        self.assertIn("float4 lightPosition[1]", self.vertex)
        self.assertIn("float4 lightDiffuse[1]", self.vertex)
        self.assertIn("normalize(mul((float3x3)modelView, normal))", self.vertex)
        self.assertIn("normalize(lightPosition[0].xyz)", self.vertex)
        self.assertIn("saturate(dot(viewNormal, sunDirection))", self.vertex)
        self.assertIn("materialDiffuse.xyz * directionalDiffuse", self.vertex)

    def test_backend_reflects_and_uploads_directional_controls(self) -> None:
        self.assertIn("packet.diagnosticWorldDirectionalDiffuseVertexColor", self.rsx)
        for name in (
            '"lightPosition[0]"', '"lightDiffuse[0]"', '"globalAmbient"',
            '"materialAmbient"', '"materialDiffuse"', '"materialEmission"',
            '"emissiveMult"',
        ):
            self.assertIn(name, self.rsx)
        self.assertIn("packet.lights[0].position.data()", self.rsx)
        self.assertIn("packet.lights[0].diffuse.data()", self.rsx)
        self.assertIn("{ 0.f, 0.f, 1.f, 0.f }", self.sink)
        self.assertIn("{ 1.f, 0.f, 0.f, 1.f }", self.sink)
        self.assertIn("{ 0.f, 1.f, 0.f, 1.f }", self.sink)

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn("light_position0=0,0,1", self.runner)
        self.assertIn("light_diffuse0=1,0,0", self.runner)
        self.assertIn("directional_dot=1", self.runner)
        self.assertIn(
            "visible_with_worldlit_directional_diffuse_vertex_color", self.runner
        )
        self.assertIn(
            "ordinary_single_player_owner_world_visible = $false", self.runner
        )
        self.assertIn("wp924_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp924.SENTINELS", self.stage)
        self.assertIn(
            "wp925-single-player-world-diagnostic-directional-diffuse.enabled",
            self.stage,
        )
        self.assertIn(
            '"worldlit_directional_diffuse_register_upload_required": True',
            self.stage,
        )
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
