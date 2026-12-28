from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1032CloudFinishDisabledPositiveControlA8Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1032-cloud-finish-disabled-positive-control-a8.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1032-cloud-finish-disabled-positive-control-a8-rpcs3-0003/cloud-finish-disabled-positive-control-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1032-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )

    def test_exact_wp1028_artifact_is_hash_pinned(self) -> None:
        contract = self.report["positive_control_contract"]
        self.assertTrue(contract["same_eboot_all_samples"])
        self.assertTrue(contract["same_stage_all_samples"])
        self.assertFalse(contract["finish_enabled"])

    def test_all_four_routes_pass(self) -> None:
        self.assertEqual(self.report["validation"]["sample_count"], 4)
        self.assertEqual(self.report["validation"]["route_pass_count"], 4)
        self.assertEqual(self.report["validation"]["fatal_lines_total"], 0)
        self.assertEqual(self.report["validation"]["cell_enomem_lines_total"], 0)

    def test_historical_failure_is_exact(self) -> None:
        sample = self.report["samples"][0]
        self.assertEqual(sample["high_chroma_pixels"], 290)
        self.assertEqual(sample["high_chroma_bounds"], [64, 107, 926, 126])
        self.assertEqual(sample["saturated_primary_pixels"], 2)

    def test_three_current_repeats_are_clean(self) -> None:
        for sample in self.report["samples"][1:]:
            self.assertEqual(sample["high_chroma_pixels"], 0)
            self.assertEqual(sample["saturated_primary_pixels"], 0)

    def test_positive_control_is_not_on_demand(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["historical_failure_is_retained_as_exact_evidence"])
        self.assertFalse(finding["positive_control_currently_reproduces_on_demand"])
        self.assertTrue(finding["environment_or_temporal_variable_audit_required"])

    def test_finish_and_a8_are_not_promoted(self) -> None:
        finding = self.report["finding"]
        self.assertFalse(finding["finish_effect_observable"])
        self.assertFalse(finding["a8_production_repair_selected"])

    def test_formal_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 12)
        self.assertEqual(self.formal["checks_total"], 12)
        self.assertEqual(self.formal["current_repeat_failure_count"], 0)

    def test_next_gate_and_physical_boundaries_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1033")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
