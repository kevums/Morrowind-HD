from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp926SinglePlayerWorldDiagnosticPointLightPrimaryContractTest(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )
        cls.rsx_header = (
            ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.hpp"
        ).read_text(encoding="utf-8")
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        cls.vertex = (
            ROOT
            / "platform/ps3/rsx/shaders/diagnostic_world_point_light_primary_vertex_color.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-point-light-primary-rpcs3-wp926.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_point_light_primary_rpcs3_wp926.py"
        ).read_text(encoding="utf-8")

    def test_shader_adds_the_production_bounded_point_light_loop(self) -> None:
        self.assertIn(
            "diagnostic_world_point_light_primary_vertex_color.vcg", self.cmake
        )
        self.assertIn("float4 lightPosition[8]", self.vertex)
        self.assertEqual(self.vertex.count("accumulatePointLight(viewPosition.xyz"), 7)
        self.assertIn("saturate(pointLightCount - 1.0)", self.vertex)
        self.assertIn("saturate(pointLightCount - 7.0)", self.vertex)
        self.assertNotIn("for (int index", self.vertex)
        self.assertIn("length(delta)", self.vertex)
        self.assertIn("attenuation(pointAttenuation, distanceToLight)", self.vertex)

    def test_backend_reflects_and_uploads_all_point_light_controls(self) -> None:
        self.assertIn("packet.diagnosticWorldPointLightPrimaryVertexColor", self.rsx)
        for name in (
            '"lightPosition[%u]"',
            '"lightAmbient[%u]"',
            '"lightDiffuse[%u]"',
            '"lightAttenuation[%u]"',
            '"pointLightCount"',
        ):
            self.assertIn(name, self.rsx)
        self.assertIn("index < packet.lights.size()", self.rsx)
        self.assertIn("packet.lights[index].attenuation.data()", self.rsx)
        self.assertIn("SubmissionPacketHeadroomWords = 2048", self.rsx_header)

    def test_controls_separate_point_diffuse_ambient_and_emission_rgb(self) -> None:
        self.assertIn("packet.lightCount = 2", self.sink)
        self.assertIn("packet.lights[1].position = { 0.f, 0.f, 1.f, 1.f }", self.sink)
        self.assertIn("packet.lights[1].ambient = { 0.f, 1.f, 0.f, 1.f }", self.sink)
        self.assertIn("packet.lights[1].diffuse = { 1.f, 0.f, 0.f, 1.f }", self.sink)
        self.assertIn("packet.lights[1].attenuation = { 1.f, 0.f, 0.f, 100.f }", self.sink)
        self.assertIn("packet.material.emission = { 0.f, 0.f, 1.f, 1.f }", self.sink)

    def test_runner_and_stage_preserve_evidence_boundaries(self) -> None:
        self.assertIn("point_light_count=2", self.runner)
        self.assertIn("indices2_7_active=0", self.runner)
        self.assertIn("loop=literal_indices_1_7", self.runner)
        self.assertIn("-and $visible", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("wp925_gate_passed = $false", self.runner)
        self.assertIn("**stage_wp925.SENTINELS", self.stage)
        self.assertIn('"bounded_point_light_loop_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
