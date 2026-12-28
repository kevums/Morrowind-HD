from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp910SinglePlayerWorldDiagnosticLightingContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(encoding="utf-8")
        cls.resource = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(encoding="utf-8")
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        cls.world_vertex = (ROOT / "platform/ps3/shader_pack/sources/world_lit.vcg").read_text(encoding="utf-8")
        cls.ui_fragment = (ROOT / "platform/ps3/shader_pack/sources/ui_textured.fcg").read_text(encoding="utf-8")
        cls.runner = (ROOT / "scripts/run-owned-goty-single-player-world-diagnostic-lighting-rpcs3-wp910.ps1").read_text(encoding="utf-8-sig")
        cls.stage = (ROOT / "tools/stage_owned_goty_single_player_world_diagnostic_lighting_rpcs3_wp910.py").read_text(encoding="utf-8")

    def test_worldlit_color0_path_uses_proven_ui_fragment_and_white_texture(self) -> None:
        self.assertIn("ensureDiagnosticTriangle", self.resource)
        self.assertIn("packet.diagnosticWorldVertexLightingFragment", self.rsx)
        self.assertIn("mVertexProgram", self.rsx)
        self.assertIn("mUiFragmentProgram", self.rsx)
        self.assertIn("bindTexture(mUiDiffuseSampler", self.rsx)
        self.assertIn("acceptDraw(packet.program)", self.rsx)
        self.assertIn("out float4 lightingOut : COLOR0", self.world_vertex)
        self.assertIn("float4 passColor : COLOR0", self.ui_fragment)
        self.assertIn("tex2D(diffuseMap, diffuseMapUV) * passColor", self.ui_fragment)
        self.assertIn("wp910-single-player-world-diagnostic-lighting.enabled", self.world)

    def test_runner_requires_exact_lighting_varying_proof_and_magenta_visibility(self) -> None:
        self.assertIn("run-owned-goty-single-player-world-diagnostic-world-vertex-rpcs3-wp909.ps1", self.runner)
        self.assertIn("vertex_program=world_lit fragment_program=ui_textured", self.runner)
        self.assertIn("varying=COLOR0 texture=white passed=1", self.runner)
        self.assertIn("Groups['uploads'].Value -eq 1", self.runner)
        self.assertIn("visible_with_worldlit_vertex_lighting_varying", self.runner)
        self.assertIn("worldlit_vertex_lighting_varying_rasterized_black", self.runner)
        self.assertIn("$rasterized = $visible -or $rasterizedBlack", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)

    def test_stage_is_owner_only_eight_sentinel_diagnostic(self) -> None:
        for work_package in range(903, 911):
            self.assertIn(f"wp{work_package}-single-player-world", self.stage)
        self.assertIn('"world_lit_vertex_shader_required": True', self.stage)
        self.assertIn('"world_lit_fragment_shader_required": False', self.stage)
        self.assertIn('"world_lit_color0_varying_required": True', self.stage)
        self.assertIn('"ui_textured_fragment_required": True', self.stage)
        self.assertIn('"diagnostic_white_texture_required": True', self.stage)
        self.assertIn('"same_native_world_target_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
