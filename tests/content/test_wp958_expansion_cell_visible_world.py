from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TRIBUNAL_EVIDENCE = ROOT / "reports/runtime/wp958-owned-tribunal-cell-rpcs3-0002"
BLOODMOON_EVIDENCE = ROOT / "reports/runtime/wp958-owned-bloodmoon-cell-rpcs3-0001"
REJECTED_EVIDENCE = ROOT / "reports/runtime/wp958-owned-tribunal-cell-rpcs3-0001"


class Wp958ExpansionCellVisibleWorldTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stager = (
            ROOT / "tools/stage_owned_goty_expansion_cell_rpcs3_wp958.py"
        ).read_text(encoding="utf-8")
        cls.runner = (
            ROOT / "scripts/run-owned-goty-expansion-cell-rpcs3-wp958.ps1"
        ).read_text(encoding="utf-8")
        cls.report = json.loads(
            (ROOT / "reports/content/wp958-expansion-cell-visible-world.json").read_text(
                encoding="utf-8"
            )
        )
        cls.audit = json.loads(
            (
                ROOT / "reports/dependencies/wp958-product-requirements-audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.adr = (
            ROOT
            / "docs/adr/0137-prove-owned-expansion-cells-before-physical-certification.md"
        ).read_text(encoding="utf-8")
        cls.tribunal = json.loads(
            (TRIBUNAL_EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.bloodmoon = json.loads(
            (BLOODMOON_EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )
        cls.rejected = json.loads(
            (REJECTED_EVIDENCE / "result.json").read_text(encoding="utf-8-sig")
        )

    def test_stage_locks_exact_wp957_image_and_owned_cell_records(self) -> None:
        self.assertIn(
            "05c148640f865c2d0e53087503a94bb4ad60c252700164ba257a2e7242cf5dfa",
            self.stager,
        )
        for token in (
            '"master": "Tribunal.esm"',
            '"cell": "Mournhold Temple"',
            '"master": "Bloodmoon.esm"',
            '"cell": "Raven Rock, Mine Entrance"',
            "target CELL",
            "owner_content_linked_not_copied",
            '"physical_ps3_evidence": False',
        ):
            self.assertIn(token, self.stager)

    def test_runner_requires_exact_cell_and_visible_framebuffer(self) -> None:
        for token in (
            "Loading cell ",
            "target_cell_activation_observed",
            "native_world_readback_passed",
            "native_world_readback_world_region_nonblack_pixels -gt 0",
            "rpcs3_is_physical_ps3_evidence = $false",
        ):
            self.assertIn(token, self.runner)

    def test_tribunal_exact_cell_gate_passed(self) -> None:
        self.assertTrue(self.tribunal["wp958_gate_passed"])
        self.assertEqual(self.tribunal["target_master"], "Tribunal.esm")
        self.assertEqual(self.tribunal["target_cell"], "Mournhold Temple")
        self.assertTrue(self.tribunal["target_cell_activation_observed"])
        self.assertEqual(self.tribunal["cell_enomem_lines"], 0)
        self.assertEqual(self.tribunal["native_world_present_world_draws"], 27)
        self.assertEqual(
            self.tribunal["native_world_readback_world_region_nonblack_pixels"], 106
        )

    def test_bloodmoon_exact_cell_gate_passed(self) -> None:
        self.assertTrue(self.bloodmoon["wp958_gate_passed"])
        self.assertEqual(self.bloodmoon["target_master"], "Bloodmoon.esm")
        self.assertEqual(
            self.bloodmoon["target_cell"], "Raven Rock, Mine Entrance"
        )
        self.assertTrue(self.bloodmoon["target_cell_activation_observed"])
        self.assertEqual(self.bloodmoon["cell_enomem_lines"], 0)
        self.assertEqual(self.bloodmoon["native_world_present_world_draws"], 62)
        self.assertEqual(
            self.bloodmoon["native_world_readback_world_region_nonblack_pixels"],
            8465,
        )

    def test_heavy_tribunal_candidate_is_rejected_capacity_evidence(self) -> None:
        self.assertFalse(self.rejected["wp958_gate_passed"])
        self.assertTrue(self.rejected["target_cell_activation_observed"])
        self.assertEqual(self.rejected["cell_enomem_lines"], 4)
        self.assertTrue(self.rejected["fatal_exception_trace_observed"])
        self.assertFalse(self.rejected["native_world_active_observed"])

    def test_report_and_full_audit_keep_content_requirement_partial(self) -> None:
        self.assertTrue(self.report["rpcs3"]["tribunal"]["gate_passed"])
        self.assertTrue(self.report["rpcs3"]["bloodmoon"]["gate_passed"])
        self.assertEqual(self.audit["summary"]["requirements_total"], 25)
        self.assertEqual(len(self.audit["audit"]), 25)
        content = {entry["id"]: entry for entry in self.audit["audit"]}[
            "REQ-CONTENT-GOTY"
        ]
        self.assertEqual(content["result"], "partial")
        self.assertIn(
            "reports/content/wp958-expansion-cell-visible-world.json",
            content["evidence"],
        )

    def test_physical_and_cecha_b_boundaries_remain_open(self) -> None:
        hardware = self.report["hardware_boundary"]
        self.assertEqual(
            hardware["single_player_physical_start_to_visible_cabin"],
            "pending_wp955",
        )
        self.assertEqual(
            hardware["tes3mp_physical_start_to_visible_world"],
            "open_not_tested",
        )
        self.assertFalse(hardware["wp958_hardware_package_created"])
        self.assertFalse(hardware["wp958_hardware_test_requested"])
        self.assertTrue(hardware["rpcs3_is_implementation_evidence_not_physical_proof"])
        self.assertIn("does not prove physical PS3 behavior", self.adr)
        self.assertIn("CECHA/B work", self.adr)


if __name__ == "__main__":
    unittest.main()
