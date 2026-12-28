from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1023CloudA8BlendTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1023-cloud-a8-blend.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1023-cloud-a8-blend-rpcs3-0001/cloud-a8-blend-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1023-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_same_storage_surface_format_only_boundary(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertTrue(boundary["same_storage"])
        self.assertEqual(boundary["changed_state"], "surface color format only")
        self.assertFalse(boundary["production_behavior_changed"])
        self.assertIn("GCM_SURFACE_X8R8G8B8", self.backend)
        self.assertIn("GCM_SURFACE_A8R8G8B8", self.backend)

    def test_duplicate_x8_draws_are_exact_one_level_controls(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["x8_first_from_pre"]["changed_pixels"], 5347)
        self.assertEqual(pixels["x8_repeat_from_first"]["changed_pixels"], 5347)
        self.assertTrue(pixels["x8_repeat_from_first"]["same_mask_as_x8_first"])

    def test_first_a8_transition_is_material(self) -> None:
        transition = self.report["pixel_results"]["a8_first_from_x8_repeat"]
        self.assertEqual(transition["changed_pixels"], 350055)
        self.assertEqual(transition["maximum_channel_delta"], 123)
        self.assertTrue(
            self.report["finding"]["surface_format_transition_is_causal_for_material_change"]
        )

    def test_a8_repeat_returns_to_exact_one_level_mask(self) -> None:
        repeat = self.report["pixel_results"]["a8_repeat_from_first"]
        self.assertEqual(repeat["changed_pixels"], 5347)
        self.assertEqual(repeat["only_delta"], [-1, -1, -1])
        self.assertTrue(repeat["same_mask_as_x8_repeat"])

    def test_a8_result_does_not_validate_standard_blend(self) -> None:
        reference = self.report["standard_alpha_reference"]
        self.assertFalse(reference["validates_standard_alpha_blending"])
        self.assertEqual(reference["exact_pixels_aligned_inputs"], 30551)
        self.assertGreater(reference["mean_absolute_channel_error_aligned_inputs"], 42)
        self.assertEqual(reference["maximum_absolute_channel_error"], 246)

    def test_transition_draw_attribution_remains_open(self) -> None:
        finding = self.report["finding"]
        self.assertFalse(finding["first_a8_material_change_attributed_to_draw"])
        self.assertEqual(
            finding["transition_vs_draw_attribution"],
            "open_requires_rebind_only_capture",
        )
        self.assertFalse(finding["production_repair_selected"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 16)
        self.assertEqual(self.formal["checks_total"], 16)
        self.assertFalse(self.formal["a8_is_proved_correct_source_alpha_blending"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1024")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
