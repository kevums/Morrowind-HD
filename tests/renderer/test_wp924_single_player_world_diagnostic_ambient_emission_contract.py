from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp924SinglePlayerWorldDiagnosticAmbientEmissionContractTest(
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
            / "platform/ps3/rsx/shaders/diagnostic_world_ambient_emission_vertex_color.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-ambient-emission-rpcs3-wp924.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_ambient_emission_rpcs3_wp924.py"
        ).read_text(encoding="utf-8")

    def test_shader_adds_channel_separated_emission(self) -> None:
        self.assertIn("diagnostic_world_ambient_emission_vertex_color.vcg", self.cmake)
        self.assertIn("float3 globalAmbient", self.vertex)
        self.assertIn("float4 materialAmbient", self.vertex)
        self.assertIn("float4 materialEmission", self.vertex)
        self.assertIn("float emissiveMult", self.vertex)
        self.assertIn("materialAmbient.xyz * globalAmbient", self.vertex)
        self.assertIn("materialEmission.xyz * emissiveMult", self.vertex)
        self.assertIn("saturate(materialLighting)", self.vertex)

    def test_backend_reflects_and_uploads_all_four_constants(self) -> None:
        self.assertIn("packet.diagnosticWorldAmbientEmissionVertexColor", self.rsx)
        for name in (
            '"globalAmbient"', '"materialAmbient"', '"materialEmission"',
            '"emissiveMult"',
        ):
            self.assertIn(name, self.rsx)
        self.assertIn("mWorldFrameState.globalAmbient.data()", self.rsx)
        self.assertIn("packet.material.ambient.data()", self.rsx)
        self.assertIn("packet.material.emission.data()", self.rsx)
        self.assertIn("packet.emissiveMultiplier", self.rsx)
        self.assertIn("{ 0.f, 0.f, 1.f, 1.f }", self.bridge)
        self.assertIn("{ 1.f, 1.f, 1.f, 1.f }", self.sink)
        self.assertIn("{ 1.f, 0.f, 0.f, 1.f }", self.sink)

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn(
            "global_ambient=0,0,1 material_ambient=1,1,1", self.runner
        )
        self.assertIn(
            "material_emission=1,0,0 emissive_mult=1", self.runner
        )
        self.assertIn(
            "visible_with_worldlit_ambient_emission_vertex_color", self.runner
        )
        self.assertIn(
            "ordinary_single_player_owner_world_visible = $false", self.runner
        )
        self.assertIn("wp923_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp923.SENTINELS", self.stage)
        self.assertIn(
            "wp924-single-player-world-diagnostic-ambient-emission.enabled",
            self.stage,
        )
        self.assertIn(
            '"worldlit_ambient_emission_register_upload_required": True',
            self.stage,
        )
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
