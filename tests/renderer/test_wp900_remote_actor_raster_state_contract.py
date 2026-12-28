from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp900RemoteActorRasterStateContractTest(unittest.TestCase):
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
            / "scripts"
            / "run-owned-goty-remote-actor-raster-state-rpcs3-wp900.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT
            / "tools"
            / "stage_owned_goty_remote_actor_raster_state_rpcs3_wp900.py"
        ).read_text(encoding="utf-8")
        cls.verifier = (
            ROOT / "tools" / "verify_remote_actor_raster_state_frames_wp900.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT
                / "reports"
                / "dependencies"
                / "wp900-remote-actor-resolved-raster-state-ab.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT
            / "docs"
            / "adr"
            / "0092-isolate-worldlit-raster-state-with-real-actor-geometry.md"
        ).read_text(encoding="utf-8")

    def test_preserve_raster_mode_is_an_independent_opt_in(self) -> None:
        self.assertIn(
            "tes3mpRemoteActorDiagnosticPreserveRasterState", self.draw
        )
        self.assertIn("wp900-remote-actor-preserve-raster.enabled", self.world)
        self.assertIn("mPreserveDiagnosticRasterState", self.world)

    def test_diagnostic_material_no_longer_implies_raster_bypass(self) -> None:
        branch = self.sink.index(
            "if (!draw.tes3mpRemoteActorDiagnosticPreserveRasterState)"
        )
        material = self.sink.index("packet.material.ambient", branch)
        self.assertLess(branch, material)
        self.assertIn("packet.depthTest = false", self.sink[branch:material])
        self.assertIn("packet.alphaTest = false", self.sink[branch:material])

    def test_runner_accepts_visible_or_eliminated_classification(self) -> None:
        self.assertIn("visible_with_resolved_raster_state", self.runner)
        self.assertIn("eliminated_by_resolved_raster_state", self.runner)
        self.assertIn("$classification -ne 'inconclusive'", self.runner)
        self.assertIn("stock_server_preserved", self.runner)
        self.assertIn("fatal_lines", self.runner)
        self.assertIn("verify_remote_actor_raster_state_frames_wp900.py", self.runner)
        self.assertIn("edge_clipped_localized", self.runner)
        self.assertIn("touches_vertical_edge", self.verifier)

    def test_stage_is_owner_only_emulator_evidence(self) -> None:
        self.assertIn("wp898-remote-actor-ab.enabled", self.stage)
        self.assertIn("wp900-remote-actor-preserve-raster.enabled", self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"owner_source_paths_included": False', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)
        self.assertIn('"distributable": False', self.stage)

    def test_report_exonerates_only_raster_state_in_rpcs3(self) -> None:
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["permutation"]["source_texture_preserved"])
        self.assertFalse(
            self.report["permutation"]["ordinary_world_lit_visibility_claimed"]
        )
        self.assertTrue(
            self.report["rpcs3"]["accepted_attempt"]["wp900_gate_passed"]
        )
        self.assertFalse(self.report["verification"]["physical_hardware_test_requested"])
        self.assertIn("RPCS3 implementation evidence only", self.adr)


if __name__ == "__main__":
    unittest.main()
