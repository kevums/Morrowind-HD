from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1020CloudFinalOutputTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1020-cloud-final-output.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1020-cloud-final-output-rpcs3-0002/cloud-final-output-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1020-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")

    def test_v2_is_same_run_and_v1_is_incomplete(self) -> None:
        self.assertFalse(self.report["iterations"]["incomplete_v1"]["accepted"])
        self.assertEqual(
            self.formal["incomplete_v1"]["reason"],
            "no same-run blended-production capture",
        )
        self.assertIn("cloud-blended-production.ppm", self.runner)
        self.assertIn("Wp1020CloudBlendedProductionImagePath", self.backend)

    def test_runtime_parameters_and_output_are_material(self) -> None:
        values = self.report["runtime_values"]
        self.assertEqual(values["texture_weight"], 1.0)
        self.assertEqual(values["opacity"], 1.0)
        self.assertEqual(values["final_alpha_nonzero_pixels"], 320342)
        self.assertEqual(values["exact_rgb_unique_colors_on_aligned_region"], 6815)
        self.assertEqual(self.formal["coverage"]["diagnostic_intersection_pixels"], 385785)

    def test_same_run_production_blend_is_exact_noop(self) -> None:
        captures = self.report["captures"]
        reference = self.report["same_run_reference"]
        self.assertEqual(captures["production_blended_changed_pixels"], 0)
        self.assertEqual(captures["pre_ppm_sha256"], captures["blended_production_ppm_sha256"])
        self.assertEqual(reference["cpu_source_alpha_blend_predicted_changed_pixels"], 236523)
        self.assertEqual(reference["observed_production_changed_pixels"], 0)

    def test_secondary_coverage_effect_is_preserved(self) -> None:
        captures = self.report["captures"]
        self.assertEqual(captures["exact_draw_additional_pixels"], 89755)
        self.assertEqual(captures["exact_draw_additional_bounds"], [0, 399, 1023, 517])
        self.assertTrue(
            self.report["finding"]["secondary_exact_fragment_coverage_order_effect_is_open"]
        )
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1021")

    def test_formal_product_and_physical_boundaries(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 15)
        self.assertEqual(self.formal["checks_total"], 15)
        self.assertFalse(self.audit["completion_claimed"])
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["visually_correct_clouds"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
