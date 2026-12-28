from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp902RemoteActorMaterialContractTest(unittest.TestCase):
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
            ROOT / "scripts/run-owned-goty-remote-actor-material-rpcs3-wp902.ps1"
        ).read_text(encoding="utf-8-sig")
        cls.stage = (
            ROOT / "tools/stage_owned_goty_remote_actor_material_rpcs3_wp902.py"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (
                ROOT / "reports/dependencies/wp902-tes3mp-ordinary-remote-actor-ab.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT / "docs/adr/0094-prove-ordinary-worldlit-tes3mp-actor-in-rpcs3.md"
        ).read_text(encoding="utf-8")

    def test_material_preservation_is_an_independent_opt_in(self) -> None:
        self.assertIn("tes3mpRemoteActorDiagnosticPreserveMaterial", self.draw)
        self.assertIn("wp902-remote-actor-preserve-material.enabled", self.world)
        self.assertIn("mPreserveDiagnosticMaterial", self.world)
        material_opt_in = self.world.split(
            "augmented.tes3mpRemoteActorDiagnosticPreserveMaterial", 1
        )[1].split("if (mTransformSinglePlayerWorldDiagnosticBounds", 1)[0]
        self.assertNotIn("augmented.frameState.globalAmbient", material_opt_in)

    def test_diagnostic_material_override_is_bypassed_only_in_wp902(self) -> None:
        self.assertIn(
            "if (!draw.tes3mpRemoteActorDiagnosticPreserveMaterial)", self.sink
        )
        self.assertIn(
            "tes3mpRemoteActorDiagnosticMaterialPreservedDrawsSubmitted",
            self.sink,
        )

    def test_runner_accepts_both_decisive_material_outcomes(self) -> None:
        self.assertIn(
            "visible_with_ordinary_material_and_lighting", self.runner
        )
        self.assertIn("eliminated_by_ordinary_material_and_lighting", self.runner)
        self.assertIn("$materialDraws -gt 0", self.runner)
        self.assertIn("stock_server_preserved", self.runner)
        self.assertIn("fatal_lines", self.runner)

    def test_stage_is_owner_only_emulator_evidence(self) -> None:
        self.assertIn("wp898-remote-actor-ab.enabled", self.stage)
        self.assertIn("wp900-remote-actor-preserve-raster.enabled", self.stage)
        self.assertIn("wp901-remote-actor-preserve-source-texture.enabled", self.stage)
        self.assertIn("wp902-remote-actor-preserve-material.enabled", self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"owner_source_paths_included": False', self.stage)
        self.assertIn('"ordinary_world_lit_visibility_claimed": False', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)
        self.assertIn('"distributable": False', self.stage)

    def test_report_closes_only_tes3mp_rpcs3_actor_visibility(self) -> None:
        self.assertFalse(self.report["completion_claimed"])
        self.assertEqual(
            self.report["explicit_start_to_visible_world_gates"][
                "tes3mp_rpcs3_ordinary_remote_actor"
            ],
            "passed",
        )
        self.assertEqual(
            self.report["explicit_start_to_visible_world_gates"][
                "single_player_rpcs3_ordinary_owner_world"
            ],
            "open",
        )
        self.assertTrue(
            self.report["rpcs3"]["accepted_attempt"]["wp902_gate_passed"]
        )
        self.assertFalse(self.report["verification"]["physical_hardware_test_requested"])
        self.assertIn("RPCS3 implementation evidence only", self.adr)


if __name__ == "__main__":
    unittest.main()
