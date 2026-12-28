from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1029CloudFinishMatchedA8Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1029-cloud-finish-matched-a8.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1029-cloud-finish-matched-variant-a8-rpcs3-0001/cloud-finish-matched-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1029-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )

    def test_binary_content_and_surface_are_matched(self) -> None:
        boundary = self.report["matched_boundary"]
        self.assertTrue(boundary["same_eboot"])
        self.assertTrue(boundary["same_linked_elf"])
        self.assertTrue(boundary["same_owner_content_tree"])
        self.assertEqual(boundary["same_main_display_surface"], "A8R8G8B8")

    def test_cpu_instrumentation_is_matched(self) -> None:
        boundary = self.report["matched_boundary"]
        self.assertTrue(boundary["same_pre_draw_stdout_shape"])
        self.assertTrue(boundary["same_post_draw_marker_shape"])
        self.assertEqual(boundary["same_marker_bytes"], 471)

    def test_both_modes_are_signature_clean(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["matched_control_high_chroma_pixels"], 0)
        self.assertEqual(pixels["matched_control_saturated_primary_pixels"], 0)
        self.assertEqual(pixels["matched_variant_high_chroma_pixels"], 0)
        self.assertEqual(pixels["matched_variant_saturated_primary_pixels"], 0)

    def test_prior_unmatched_control_signature_is_retained(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["wp1028_unmatched_control_high_chroma_pixels"], 290)
        self.assertEqual(pixels["wp1028_unmatched_control_saturated_primary_pixels"], 2)

    def test_finish_effect_is_not_distinguished(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["common_pre_draw_cpu_timing_perturbation_sufficient_in_control"])
        self.assertFalse(finding["finish_effect_distinguished_from_common_instrumentation"])
        self.assertFalse(finding["finish_isolated_as_suppression_cause"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 14)
        self.assertEqual(self.formal["checks_total"], 14)
        self.assertFalse(self.formal["finish_isolated_as_suppression_cause"])

    def test_no_production_repair_is_selected(self) -> None:
        self.assertFalse(self.formal["production_repair_selected"])
        self.assertFalse(self.report["finding"]["a8_production_repair_selected"])
        self.assertFalse(self.report["claims"]["correct_exterior_rendering"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1030")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
