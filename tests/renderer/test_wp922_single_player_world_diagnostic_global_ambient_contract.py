from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp922SinglePlayerWorldDiagnosticGlobalAmbientContractTest(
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
            / "platform/ps3/rsx/shaders/diagnostic_world_global_ambient_vertex_color.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-global-ambient-rpcs3-wp922.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_global_ambient_rpcs3_wp922.py"
        ).read_text(encoding="utf-8")

    def test_shader_isolates_global_ambient_with_complete_interface(self) -> None:
        self.assertIn("diagnostic_world_global_ambient_vertex_color.vcg", self.cmake)
        self.assertIn("float3 globalAmbient", self.vertex)
        self.assertIn(
            "lightingOut = float4(globalAmbient, 1.0) * vertexColor", self.vertex
        )
        for output in (
            "TEXCOORD0", "TEXCOORD1", "TEXCOORD2", "TEXCOORD3",
            "TEXCOORD4", "COLOR0", "COLOR1",
        ):
            self.assertIn(output, self.vertex)

    def test_backend_reflects_and_uploads_production_named_constant(self) -> None:
        self.assertIn("packet.diagnosticWorldGlobalAmbientVertexColor", self.rsx)
        self.assertIn(
            'mDiagnosticWorldGlobalAmbientVertexColorVertexProgram,\n'
            '                "globalAmbient"',
            self.rsx,
        )
        self.assertIn("mWorldFrameState.globalAmbient.data()", self.rsx)
        self.assertIn("singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColor", self.bridge)

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn("global_ambient=1,0,1 source=frame_state", self.runner)
        self.assertIn(
            "visible_with_worldlit_global_ambient_vertex_color", self.runner
        )
        self.assertIn(
            "ordinary_single_player_owner_world_visible = $false", self.runner
        )
        self.assertIn("wp921_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp921.SENTINELS", self.stage)
        self.assertIn(
            "wp922-single-player-world-diagnostic-global-ambient.enabled",
            self.stage,
        )
        self.assertIn(
            '"worldlit_global_ambient_register_upload_required": True', self.stage
        )
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
