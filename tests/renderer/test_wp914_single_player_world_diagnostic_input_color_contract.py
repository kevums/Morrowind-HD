from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp914SinglePlayerWorldDiagnosticInputColorContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.resource = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )
        cls.cmake = (ROOT / "platform/ps3/rsx/CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        cls.vertex = (
            ROOT / "platform/ps3/rsx/shaders/diagnostic_world_input_vertex_color.vcg"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-input-color-rpcs3-wp914.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_input_color_rpcs3_wp914.py"
        ).read_text(encoding="utf-8")

    def test_vertex_retains_exact_inputs_and_reduces_outputs(self) -> None:
        self.assertIn("diagnostic_world_input_vertex_color.vcg", self.cmake)
        for line in (
            "float4 position : POSITION",
            "float3 normal : NORMAL",
            "float2 texcoord : TEXCOORD0",
            "float4 vertexColor : COLOR0",
            "out float4 clipPosition : POSITION",
            "out float2 diffuseMapUV : TEXCOORD0",
            "out float4 lightingOut : COLOR0",
        ):
            self.assertIn(line, self.vertex)
        self.assertIn("saturate(normal.z)", self.vertex)
        self.assertNotIn("TEXCOORD1", self.vertex)
        self.assertNotIn("COLOR1", self.vertex)
        self.assertNotIn("shadowMatrix", self.vertex)

    def test_backend_requires_matching_indices_and_binds_all_inputs(self) -> None:
        self.assertIn("packet.diagnosticWorldInputVertexColor", self.rsx)
        self.assertIn(
            "mDiagnosticWorldInputVertexColorPositionAttribute->index\n"
            "                == mPositionAttribute->index",
            self.rsx,
        )
        self.assertIn("mDiagnosticWorldInputVertexColorNormalAttribute->index", self.rsx)
        self.assertIn("== mNormalAttribute->index", self.rsx)
        self.assertIn("== mTexcoordAttribute->index", self.rsx)
        self.assertIn("== mColorAttribute->index", self.rsx)
        self.assertIn("offsetof(Renderer::NativeWorldVertex, normal)", self.rsx)
        self.assertIn("offsetof(Renderer::NativeWorldVertex, color)", self.rsx)
        self.assertIn("ensureDiagnosticTriangle", self.resource)

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn("input_indices=0,1,2,3", self.runner)
        self.assertIn("signature_match=1 normal_factor=1", self.runner)
        self.assertIn("visible_with_worldlit_input_vertex_color", self.runner)
        self.assertIn("worldlit_input_vertex_color_rasterized_black", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)
        self.assertIn("wp913_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only_and_not_physical(self) -> None:
        self.assertIn("**stage_wp913.SENTINELS", self.stage)
        self.assertIn("wp914-single-player-world-diagnostic-input-color.enabled", self.stage)
        self.assertIn('"exact_worldlit_input_signature_required": True', self.stage)
        self.assertIn('"minimal_output_signature_required": True', self.stage)
        self.assertIn('"worldlit_reflected_input_indices_required": [0, 1, 2, 3]', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
