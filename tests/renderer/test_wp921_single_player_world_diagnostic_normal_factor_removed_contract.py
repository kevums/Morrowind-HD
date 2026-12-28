from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp921SinglePlayerWorldDiagnosticNormalFactorRemovedContractTest(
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
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-single-player-world-diagnostic-normal-factor-removed-rpcs3-wp921.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_single_player_world_diagnostic_normal_factor_removed_rpcs3_wp921.py"
        ).read_text(encoding="utf-8")

    def test_bridge_reuses_exact_wp913_vertex_program(self) -> None:
        self.assertIn(
            "wp921-single-player-world-diagnostic-normal-factor-removed.enabled",
            self.bridge,
        )
        self.assertIn(
            ".singlePlayerWorldDiagnosticWorldSignatureVertexColor\n"
            "                                = true;",
            self.bridge,
        )
        self.assertIn(
            "vertex_program=diagnostic_world_signature_vertex_color",
            self.bridge,
        )

    def test_no_duplicate_normal_factor_removed_shader_exists(self) -> None:
        self.assertNotIn("diagnostic_world_normal_factor_removed", self.cmake)
        self.assertNotIn("diagnosticWorldNormalFactorRemoved", self.rsx)
        self.assertFalse(
            (
                ROOT
                / "platform/ps3/rsx/shaders/diagnostic_world_normal_factor_removed_vertex_color.vcg"
            ).exists()
        )

    def test_runner_preserves_evidence_boundaries(self) -> None:
        self.assertIn("normal_factor=removed", self.runner)
        self.assertIn(
            "visible_with_worldlit_normal_factor_removed_vertex_color",
            self.runner,
        )
        self.assertIn(
            "ordinary_single_player_owner_world_visible = $false", self.runner
        )
        self.assertIn("wp920_gate_passed = $false", self.runner)

    def test_stage_is_owner_linked_rpcs3_only(self) -> None:
        self.assertIn("**stage_wp920.SENTINELS", self.stage)
        self.assertIn(
            "wp921-single-player-world-diagnostic-normal-factor-removed.enabled",
            self.stage,
        )
        self.assertIn('"wp913_vertex_program_reused": True', self.stage)
        self.assertIn('"normal_factor_removed_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)


if __name__ == "__main__":
    unittest.main()
