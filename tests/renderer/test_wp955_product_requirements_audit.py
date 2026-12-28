from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REQUIREMENTS = ROOT / "config/product-requirements-v1.json"
AUDIT = ROOT / "reports/dependencies/wp955-product-requirements-audit.json"


class Wp955ProductRequirementsAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.requirements = json.loads(REQUIREMENTS.read_text(encoding="utf-8"))
        cls.audit = json.loads(AUDIT.read_text(encoding="utf-8"))

    def test_every_requirement_is_reaudited_and_summary_matches(self) -> None:
        required = [entry["id"] for entry in self.requirements["requirements"]]
        audited = [entry["id"] for entry in self.audit["audit"]]
        self.assertEqual(audited, required)
        counts: dict[str, int] = {}
        for entry in self.audit["audit"]:
            counts[entry["result"]] = counts.get(entry["result"], 0) + 1
        summary = self.audit["summary"]
        self.assertEqual(summary["requirements_total"], 25)
        for result in ("verified", "partial", "external_sources_missing", "not_implemented"):
            self.assertEqual(summary[result], counts[result])
        self.assertFalse(self.audit["completion_claimed"])

    def test_every_cited_evidence_path_exists(self) -> None:
        for entry in self.audit["audit"]:
            for relative in entry["evidence"]:
                self.assertTrue((ROOT / relative).is_file(), relative)

    def test_wp893_stereo_modes_are_partial_not_complete(self) -> None:
        results = {entry["id"]: entry["result"] for entry in self.audit["audit"]}
        self.assertEqual(results["REQ-STEREO-FRAMEPACKED"], "partial")
        self.assertEqual(results["REQ-STEREO-FRAMESEQUENTIAL"], "partial")
        self.assertEqual(results["REQ-STEREO-SBS"], "partial")
        self.assertEqual(results["REQ-STEREO-DEPTH"], "partial")

    def test_next_gate_keeps_sp_tes3mp_and_cecha_boundaries_explicit(self) -> None:
        next_work = self.audit["next_work"]
        self.assertEqual(next_work["work_package"], "WP-955")
        self.assertIn("single-player", next_work["objective"])
        later = "\n".join(next_work["later_gates"])
        self.assertIn("TES3MP physical start-to-visible-world", later)
        self.assertTrue(next_work["cecha_b_deferred"])
        result = next(
            entry for entry in self.audit["audit"] if entry["id"] == "REQ-CECHA-B"
        )
        self.assertEqual(result["result"], "not_implemented")


if __name__ == "__main__":
    unittest.main()
