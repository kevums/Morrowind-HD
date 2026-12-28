from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp908SinglePlayerWorldDiagnosticUnlitContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(encoding="utf-8")
        cls.resource = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(encoding="utf-8")
        cls.rsx = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")
        cls.runner = (ROOT / "scripts/run-owned-goty-single-player-world-diagnostic-unlit-rpcs3-wp908.ps1").read_text(encoding="utf-8-sig")
        cls.stage = (ROOT / "tools/stage_owned_goty_single_player_world_diagnostic_unlit_rpcs3_wp908.py").read_text(encoding="utf-8")

    def test_unlit_path_uses_magenta_vertices_and_existing_ui_program_on_world_target(self) -> None:
        self.assertIn("ensureDiagnosticUnlitTriangle", self.resource)
        self.assertIn("{ 1.f, 0.f, 1.f, 1.f }", self.resource)
        self.assertIn("packet.diagnosticUnlitColor", self.rsx)
        self.assertIn("mUiVertexProgram", self.rsx)
        self.assertIn("mUiFragmentProgram", self.rsx)
        self.assertIn("acceptDraw(packet.program)", self.rsx)
        self.assertIn("wp908-single-player-world-diagnostic-unlit.enabled", self.world)

    def test_runner_requires_exact_unlit_proof_and_magenta_visibility(self) -> None:
        self.assertIn("run-owned-goty-single-player-world-diagnostic-triangle-rpcs3-wp907.ps1", self.runner)
        self.assertIn("program=ui_textured passed=1", self.runner)
        self.assertIn("Groups['uploads'].Value -eq 1", self.runner)
        self.assertIn("visible_with_unlit_single_player_diagnostic_triangle", self.runner)
        self.assertIn("ordinary_single_player_owner_world_visible = $false", self.runner)

    def test_stage_is_owner_only_six_sentinel_diagnostic(self) -> None:
        for work_package in range(903, 909):
            self.assertIn(f"wp{work_package}-single-player-world", self.stage)
        self.assertIn('"world_lit_shader_required": False', self.stage)
        self.assertIn('"same_native_world_target_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
