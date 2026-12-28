from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1030CloudFinishSilentA8Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1030-cloud-finish-silent-a8.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1030-cloud-finish-silent-variant-a8-rpcs3-0001/cloud-finish-silent-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1030-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )

    def test_binary_content_and_surface_are_matched(self) -> None:
        boundary = self.report["matched_boundary"]
        self.assertTrue(boundary["same_eboot"])
        self.assertTrue(boundary["same_linked_elf"])
        self.assertTrue(boundary["same_owner_content_tree"])
        self.assertEqual(boundary["same_main_display_surface"], "A8R8G8B8")

    def test_boundary_is_silent(self) -> None:
        boundary = self.report["matched_boundary"]
        self.assertFalse(boundary["cloud_boundary_stdout"])
        self.assertFalse(boundary["cloud_boundary_marker_io"])
        self.assertFalse(boundary["transfer_or_readback_in_cloud_boundary"])

    def test_finish_is_the_only_dynamic_difference(self) -> None:
        boundary = self.report["matched_boundary"]
        self.assertEqual(boundary["control_finish_count"], 0)
        self.assertEqual(boundary["variant_finish_count"], 1)
        self.assertEqual(boundary["only_dynamic_difference"], "one rsxFinish in variant")

    def test_both_silent_modes_are_signature_clean(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["silent_control_high_chroma_pixels"], 0)
        self.assertEqual(pixels["silent_control_saturated_primary_pixels"], 0)
        self.assertEqual(pixels["silent_variant_high_chroma_pixels"], 0)
        self.assertEqual(pixels["silent_variant_saturated_primary_pixels"], 0)

    def test_prior_intermittent_failures_are_retained(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["wp1025_high_chroma_pixels"], 22291)
        self.assertEqual(pixels["wp1028_high_chroma_pixels"], 290)

    def test_finish_effect_is_not_observable(self) -> None:
        finding = self.report["finding"]
        self.assertFalse(finding["finish_effect_observable"])
        self.assertFalse(finding["finish_isolated_as_suppression_cause"])
        self.assertTrue(finding["ordinary_a8_failure_is_intermittent"])
        self.assertTrue(finding["repeated_control_sampling_required"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertFalse(self.formal["production_repair_selected"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1031")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
