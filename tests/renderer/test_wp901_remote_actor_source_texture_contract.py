from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp901RemoteActorSourceTextureContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.draw = (ROOT / "platform/ps3/osg/OsgRenderLeafBridge.hpp").read_text(
            encoding="utf-8"
        )
        cls.world = (ROOT / "platform/ps3/osg/OsgNativeWorldBridge.cpp").read_text(
            encoding="utf-8"
        )
        cls.sink = (ROOT / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT
            / "scripts/run-owned-goty-remote-actor-source-texture-rpcs3-wp901.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools/stage_owned_goty_remote_actor_source_texture_rpcs3_wp901.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports/dependencies/wp901-remote-actor-source-texture-ab.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT
            / "docs/adr/0093-isolate-worldlit-source-texture-with-real-actor-geometry.md"
        ).read_text(encoding="utf-8")

    def test_source_texture_preservation_is_an_independent_opt_in(self) -> None:
        self.assertIn(
            "tes3mpRemoteActorDiagnosticPreserveSourceTexture", self.draw
        )
        self.assertIn(
            "wp901-remote-actor-preserve-source-texture.enabled", self.world
        )
        self.assertIn("mPreserveDiagnosticSourceTexture", self.world)

    def test_diagnostic_white_texture_is_bypassed_only_in_wp901_mode(self) -> None:
        self.assertIn(
            "&& !draw.tes3mpRemoteActorDiagnosticPreserveSourceTexture",
            self.sink,
        )
        self.assertIn(
            "tes3mpRemoteActorDiagnosticSourceTextureDrawsSubmitted",
            self.sink,
        )

    def test_runner_accepts_both_decisive_source_texture_outcomes(self) -> None:
        self.assertIn(
            "visible_with_source_texture_and_diagnostic_material", self.runner
        )
        self.assertIn("eliminated_by_source_texture_path", self.runner)
        self.assertIn("$diagnosticTextureUploads -eq 0", self.runner)
        self.assertIn("$sourceTextureDraws -gt 0", self.runner)
        self.assertIn("stock_server_preserved", self.runner)
        self.assertIn("fatal_lines", self.runner)

    def test_stage_is_owner_only_emulator_evidence(self) -> None:
        self.assertIn("wp898-remote-actor-ab.enabled", self.stage)
        self.assertIn("wp900-remote-actor-preserve-raster.enabled", self.stage)
        self.assertIn(
            "wp901-remote-actor-preserve-source-texture.enabled", self.stage
        )
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"owner_source_paths_included": False', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)
        self.assertIn('"distributable": False', self.stage)

    def test_report_exonerates_only_source_texture_in_rpcs3(self) -> None:
        self.assertFalse(self.report["completion_claimed"])
        self.assertTrue(self.report["permutation"]["source_texture_preserved"])
        self.assertFalse(self.report["permutation"]["source_material_preserved"])
        self.assertFalse(
            self.report["permutation"]["ordinary_world_lit_visibility_claimed"]
        )
        self.assertTrue(
            self.report["rpcs3"]["accepted_attempt"]["wp901_gate_passed"]
        )
        self.assertFalse(self.report["verification"]["physical_hardware_test_requested"])
        self.assertIn("RPCS3 implementation evidence only", self.adr)


if __name__ == "__main__":
    unittest.main()
