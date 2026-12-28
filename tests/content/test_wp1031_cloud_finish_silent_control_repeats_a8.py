from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1031CloudFinishSilentControlRepeatsA8Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1031-cloud-finish-silent-control-repeats-a8.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1031-cloud-finish-silent-control-a8-rpcs3-0003/cloud-finish-silent-control-repeats-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1031-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )

    def test_exact_control_is_hash_pinned(self) -> None:
        contract = self.report["control_contract"]
        self.assertTrue(contract["same_eboot_all_samples"])
        self.assertTrue(contract["same_stage_all_samples"])
        self.assertEqual(contract["finish_count_each"], 0)

    def test_control_boundary_is_silent(self) -> None:
        contract = self.report["control_contract"]
        self.assertFalse(contract["cloud_boundary_stdout"])
        self.assertFalse(contract["cloud_boundary_marker_io"])
        self.assertFalse(contract["production_behavior_changed"])

    def test_four_independent_routes_pass(self) -> None:
        self.assertEqual(len(self.report["samples"]), 4)
        self.assertEqual(self.report["validation"]["route_pass_count"], 4)
        self.assertEqual(len({sample["frame_sha256"] for sample in self.report["samples"]}), 4)

    def test_all_four_controls_are_signature_clean(self) -> None:
        for sample in self.report["samples"]:
            self.assertEqual(sample["high_chroma_pixels"], 0)
            self.assertEqual(sample["saturated_primary_pixels"], 0)

    def test_zero_failures_do_not_certify_repair(self) -> None:
        statistics = self.report["statistics"]
        self.assertEqual(statistics["observed_failure_count"], 0)
        self.assertGreater(statistics["one_sided_95pct_zero_failure_upper_bound"], 0.5)
        self.assertFalse(self.report["finding"]["a8_production_repair_selected"])

    def test_prior_positive_controls_are_retained(self) -> None:
        retained = self.report["retained_failure_evidence"]
        self.assertEqual(retained["wp1025_high_chroma_pixels"], 22291)
        self.assertEqual(retained["wp1028_high_chroma_pixels"], 290)
        self.assertTrue(retained["wp1028_exact_stage_available"])

    def test_formal_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 12)
        self.assertEqual(self.formal["checks_total"], 12)
        self.assertTrue(self.formal["wp1028_positive_control_repetition_required"])

    def test_next_gate_and_physical_boundaries_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1032")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
