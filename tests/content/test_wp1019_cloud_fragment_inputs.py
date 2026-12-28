from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1019CloudFragmentInputsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1019-cloud-fragment-inputs.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1019-cloud-fragment-inputs-rpcs3-0002/cloud-fragment-inputs-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1019-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )
        cls.runner = (
            ROOT / "scripts/run-owned-goty-door-activation-rpcs3-wp961.ps1"
        ).read_text(encoding="utf-8")

    def test_rejected_runtime_patched_plane_is_excluded(self) -> None:
        rejected = self.report["rejected_iteration"]
        self.assertFalse(rejected["accepted"])
        self.assertIn("row 514", rejected["symptom"])
        self.assertFalse(self.formal["rejected_v1"]["accepted"])
        self.assertEqual(self.formal["rejected_v1"]["sampled_alpha_bounds"], [0, 0, 1279, 514])

    def test_corrected_planes_are_immutable_and_aligned(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        coverage = self.formal["aligned_coverage"]
        self.assertEqual(boundary["immutable_selector_patched_microcodes"], 4)
        self.assertIn("mDiagnosticCloudFragmentInputsMicrocodes", self.backend)
        self.assertEqual(coverage["union_pixels"], 385785)
        self.assertEqual(coverage["intersection_pixels"], 385760)
        self.assertEqual(coverage["bounds"], [0, 0, 1279, 306])
        self.assertIn("cloud-fragment-inputs-pre.ppm", self.runner)

    def test_fragment_inputs_are_material(self) -> None:
        inputs = self.report["fragment_inputs"]
        self.assertEqual(inputs["sampled_alpha_minimum_byte"], 4)
        self.assertEqual(inputs["sampled_alpha_maximum_byte"], 254)
        self.assertEqual(inputs["expected_source_alpha_nonzero_pixels"], 384899)
        self.assertEqual(inputs["expected_source_alpha_at_least_one_over_255_pixels"], 382511)
        self.assertAlmostEqual(inputs["expected_source_alpha_mean"], 0.3152786081946178)

    def test_wp1017_one_level_output_is_contradicted_not_repaired(self) -> None:
        comparison = self.report["wp1017_exact_comparison"]
        self.assertTrue(comparison["pre_frame_byte_identical"])
        self.assertEqual(comparison["wp1017_changed_pixels"], 5346)
        self.assertTrue(comparison["wp1017_changed_set_is_strict_subset_of_wp1019_coverage"])
        self.assertAlmostEqual(comparison["expected_source_alpha_mean_on_wp1017_changed_set"], 0.8837928978652632)
        self.assertFalse(comparison["comparison_is_production_repair"])
        self.assertEqual(self.report["selected_follow_on"]["work_package"], "WP-1020")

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
