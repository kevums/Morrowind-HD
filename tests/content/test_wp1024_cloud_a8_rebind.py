from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1024CloudA8RebindTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1024-cloud-a8-rebind.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1024-cloud-a8-rebind-rpcs3-0001/cloud-a8-rebind-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1024-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_draw_count_sequence_is_explicit(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertEqual(boundary["draws_after_rebind"], [0, 0, 1, 2, 2])
        self.assertTrue(boundary["same_storage"])
        self.assertFalse(boundary["production_behavior_changed"])
        self.assertIn("draws_after_rebind=0,0,1,2,2", self.backend)

    def test_a8_rebind_only_is_bit_identical(self) -> None:
        result = self.report["pixel_results"]["a8_rebind_from_pre"]
        self.assertEqual(result["changed_pixels"], 0)
        self.assertTrue(result["bit_identical"])

    def test_first_a8_draw_is_material(self) -> None:
        result = self.report["pixel_results"]["a8_first_draw_from_rebind"]
        self.assertEqual(result["changed_pixels"], 330486)
        self.assertEqual(result["difference_bounds"], [0, 0, 1279, 273])
        self.assertEqual(result["maximum_channel_delta"], 38)

    def test_x8_rebind_only_is_bit_identical(self) -> None:
        result = self.report["pixel_results"]["x8_rebind_from_a8_repeat"]
        self.assertEqual(result["changed_pixels"], 0)
        self.assertTrue(result["bit_identical"])

    def test_standard_alpha_reference_matches_within_one_lsb(self) -> None:
        reference = self.report["standard_alpha_reference"]
        self.assertTrue(reference["validates_standard_alpha_blending_within_one_lsb"])
        self.assertEqual(reference["exact_pixels"], 295437)
        self.assertLess(reference["mean_absolute_channel_error"], 0.09)
        self.assertEqual(reference["maximum_absolute_channel_error"], 1)
        self.assertEqual(reference["changed_pixel_count_difference"], 176)

    def test_transition_draw_attribution_is_resolved(self) -> None:
        finding = self.report["finding"]
        self.assertFalse(finding["a8_rebind_changes_rgb"])
        self.assertTrue(finding["first_a8_draw_causes_material_change"])
        self.assertFalse(finding["x8_rebind_changes_rgb"])
        self.assertEqual(
            finding["transition_vs_draw_attribution"],
            "resolved_material_change_occurs_on_first_a8_draw",
        )

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 17)
        self.assertEqual(self.formal["checks_total"], 17)
        self.assertTrue(self.formal["a8_is_proved_source_alpha_blending_within_one_lsb"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1025")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
