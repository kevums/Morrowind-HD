from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REQUIREMENTS = ROOT / "config" / "product-requirements-v1.json"
AUDIT = ROOT / "reports" / "dependencies" / "wp892-product-requirements-audit.json"
DISPLAY = ROOT / "platform" / "ps3" / "renderer" / "DisplayProfilePolicy.hpp"


class Wp892ProductRequirementsAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.requirements = json.loads(REQUIREMENTS.read_text(encoding="utf-8"))
        cls.audit = json.loads(AUDIT.read_text(encoding="utf-8"))
        cls.display_at_checkpoint = subprocess.check_output(
            [
                "git",
                "show",
                f"{cls.audit['source_checkpoint']}:{DISPLAY.relative_to(ROOT).as_posix()}",
            ],
            cwd=ROOT,
            text=True,
        )

    def test_every_requirement_has_exactly_one_audit_result(self) -> None:
        required = [entry["id"] for entry in self.requirements["requirements"]]
        audited = [entry["id"] for entry in self.audit["audit"]]
        self.assertEqual(len(required), 25)
        self.assertEqual(len(required), len(set(required)))
        self.assertEqual(audited, required)

    def test_every_cited_evidence_path_exists(self) -> None:
        for entry in self.audit["audit"]:
            for relative_path in entry["evidence"]:
                self.assertTrue((ROOT / relative_path).is_file(), relative_path)

    def test_summary_matches_results_and_completion_is_not_claimed(self) -> None:
        counts: dict[str, int] = {}
        for entry in self.audit["audit"]:
            counts[entry["result"]] = counts.get(entry["result"], 0) + 1
        summary = self.audit["summary"]
        self.assertEqual(summary["requirements_total"], len(self.audit["audit"]))
        self.assertEqual(summary["verified"], counts["verified"])
        self.assertEqual(summary["partial"], counts["partial"])
        self.assertEqual(
            summary["external_sources_missing"], counts["external_sources_missing"]
        )
        self.assertEqual(summary["not_implemented"], counts["not_implemented"])
        self.assertFalse(self.audit["completion_claimed"])

    def test_missing_stereo_modes_are_not_folded_into_frame_packed(self) -> None:
        results = {entry["id"]: entry["result"] for entry in self.audit["audit"]}
        self.assertEqual(results["REQ-STEREO-FRAMEPACKED"], "partial")
        self.assertEqual(results["REQ-STEREO-FRAMESEQUENTIAL"], "not_implemented")
        self.assertEqual(results["REQ-STEREO-SBS"], "not_implemented")
        self.assertNotIn("FrameSequential", self.display_at_checkpoint)
        self.assertNotIn("SideBySide", self.display_at_checkpoint)

    def test_hardware_geometry_and_true_maximum_load_remain_open(self) -> None:
        contradictions = "\n".join(self.audit["contradictions_exposed"])
        self.assertIn("No physical run has displayed in-game geometry", contradictions)
        self.assertIn("gamepad 1080p30", contradictions)
        self.assertIn("dual-Move frame-packed", contradictions)

    def test_cecha_research_does_not_gate_regular_ps3(self) -> None:
        requirement = next(
            entry
            for entry in self.requirements["requirements"]
            if entry["id"] == "REQ-CECHA-B"
        )
        self.assertEqual(requirement["classification"], "stretch_goal_but_required_option")
        self.assertIn(
            "ordinary PS3 compatibility never depends on PS2 hardware",
            requirement["acceptance"],
        )

if __name__ == "__main__":
    unittest.main()
