from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OVERLAY = (
    ROOT
    / "overlays"
    / "openscenegraph-3.6.5"
    / "wp899-guard-null-mipmap-entrypoint.patch"
)
STAGE = ROOT / "tools" / "stage_owned_goty_autosave_mipmap_rpcs3_wp899.py"
AUTOSAVE_OVERLAY = (
    ROOT
    / "overlays"
    / "openmw-0.51.0"
    / "wp899-diagnostic-autosave-mipmap-gate.patch"
)
REPORT = ROOT / "reports" / "dependencies" / "wp899-single-player-autosave-mipmap-survival.json"
ADR = ROOT / "docs" / "adr" / "0091-guard-optional-osg-mipmap-dispatch.md"


class Wp899AutosaveMipmapBoundaryEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.overlay = OVERLAY.read_text(encoding="utf-8")
        cls.stage = STAGE.read_text(encoding="utf-8")
        cls.autosave_overlay = AUTOSAVE_OVERLAY.read_text(encoding="utf-8")
        cls.report = json.loads(REPORT.read_text(encoding="utf-8"))
        cls.adr = ADR.read_text(encoding="utf-8")

    def test_mipmap_callback_does_not_call_a_null_entry_point(self) -> None:
        self.assertIn("diff --git a/src/osg/Texture.cpp", self.overlay)
        self.assertIn("void Texture::mipmapAfterTexImage", self.overlay)
        self.assertIn("if (ext && ext->glGenerateMipmap)", self.overlay)
        self.assertEqual(
            self.overlay.count("ext->glGenerateMipmap(textureObject->target())"),
            2,
        )
        self.assertIn("optional extension entry point is not callable", self.overlay)

    def test_stage_is_exact_single_player_owner_only_emulator_evidence(self) -> None:
        self.assertIn(EBOOT_SHA256 := "302f3c80fe40915e709c6831ce0ae4ffd679d61d15d3c9eb90b3e2b61b1c5562", self.stage)
        self.assertEqual(len(EBOOT_SHA256), 64)
        self.assertIn('"expected_session_mode": "SinglePlayer"', self.stage)
        self.assertIn('"single_player_selection_sentinel": True', self.stage)
        self.assertIn('"autosave_survival_required": True', self.stage)
        self.assertIn('"owner_content_linked_not_copied": True', self.stage)
        self.assertIn('"owner_source_paths_included": False', self.stage)
        self.assertIn('"distributable": False', self.stage)
        self.assertIn('"rpcs3_only": True', self.stage)
        self.assertIn('"physical_hardware_target": False', self.stage)
        self.assertIn("wp899-autosave-mipmap.enabled", self.stage)
        self.assertIn("additional_sentinel_files", self.stage)

    def test_autosave_gate_is_psl1ght_sentinel_scoped_and_one_shot(self) -> None:
        self.assertIn("diff --git a/apps/openmw/engine.cpp", self.autosave_overlay)
        self.assertEqual(self.autosave_overlay.count("#if defined(__PSL1GHT__)"), 2)
        self.assertIn("wp899-autosave-mipmap.enabled", self.autosave_overlay)
        self.assertIn("wp899AutosavePending = false", self.autosave_overlay)
        self.assertIn('mStateManager->quickSave("Autosave")', self.autosave_overlay)
        self.assertIn("stage=requested", self.autosave_overlay)
        self.assertIn("stage=complete", self.autosave_overlay)

    def test_report_keeps_emulator_and_physical_boundaries_separate(self) -> None:
        self.assertFalse(self.report["completion_claimed"])
        self.assertFalse(self.report["staging"]["physical_hardware_target"])
        self.assertFalse(
            self.report["rpcs3"]["accepted_attempt"]["framebuffer"]
            ["ordinary_textured_world_geometry_claimed_visible"]
        )
        self.assertFalse(self.report["audit_progress"]["tes3mp_gate_changed"])
        self.assertFalse(self.report["verification"]["physical_hardware_test_requested"])
        self.assertIn("does not prove physical PS3 behavior", self.adr)
        self.assertIn("ordinary textured world geometry is visible", self.adr)


if __name__ == "__main__":
    unittest.main()
