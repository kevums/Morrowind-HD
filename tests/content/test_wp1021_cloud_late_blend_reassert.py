from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1021CloudLateBlendReassertTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1021-cloud-late-blend-reassert.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1021-cloud-late-blend-reassert-rpcs3-0001/cloud-late-blend-reassert-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1021-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_exact_one_command_boundary_is_encoded(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertEqual(boundary["changed_render_state_commands"], ["blend enable"])
        self.assertIn("wp1021-cloud-late-blend-reassert.enabled", self.backend)
        self.assertIn("changed_render_state_commands=blend_enable_only", self.backend)

    def test_control_and_variant_remain_one_level_accumulations(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["control_from_pre"]["changed_pixels"], 51587)
        self.assertEqual(pixels["control_from_pre"]["maximum_channel_delta"], 1)
        self.assertEqual(pixels["reasserted_from_control"]["changed_pixels"], 50995)
        self.assertEqual(pixels["reasserted_from_control"]["maximum_channel_delta"], 1)
        self.assertEqual(pixels["reasserted_from_pre"]["maximum_channel_delta"], 2)

    def test_late_enable_is_not_overclaimed(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["late_blend_enable_adds_no_new_pixel_coverage"])
        self.assertFalse(finding["late_blend_enable_is_material_production_repair"])
        self.assertEqual(
            finding["command_has_zero_effect_independent_of_duplicate_draw"],
            "not_claimed_without_an_A_A_B_duplicate_draw_control",
        )
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1022")

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 15)
        self.assertEqual(self.formal["checks_total"], 15)
        self.assertEqual(
            self.formal["classification"],
            "late_blend_enable_reassert_adds_only_duplicate_one_level_accumulation",
        )
        self.assertFalse(self.formal["late_blend_enable_is_production_repair"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1022")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
