from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1028CloudFinishDisabledA8Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1028-cloud-finish-disabled-a8.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1028-cloud-finish-disabled-a8-rpcs3-0001/cloud-finish-disabled-a8-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1028-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )

    def test_binary_content_and_surface_are_matched(self) -> None:
        boundary = self.report["matched_boundary"]
        self.assertTrue(boundary["same_eboot"])
        self.assertTrue(boundary["same_linked_elf"])
        self.assertTrue(boundary["same_owner_content_tree"])
        self.assertEqual(boundary["same_main_display_surface"], "A8R8G8B8")

    def test_finish_sentinel_is_the_stage_difference(self) -> None:
        boundary = self.report["matched_boundary"]
        self.assertEqual(
            boundary["enabled_stage_only_sentinel"],
            "wp1027-cloud-finish-only-a8.enabled",
        )
        self.assertEqual(boundary["finish_enabled_run_finish_count"], 1)
        self.assertEqual(boundary["finish_disabled_run_finish_count"], 0)

    def test_disabled_control_reproduces_reduced_signature(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["finish_disabled_high_chroma_pixels"], 290)
        self.assertEqual(pixels["finish_disabled_high_chroma_bounds"], [64, 107, 926, 126])
        self.assertEqual(pixels["finish_disabled_saturated_primary_pixels"], 2)
        self.assertEqual(pixels["disabled_wp1025_high_chroma_location_overlap"], 49)

    def test_finish_enabled_variant_suppresses_signature(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["finish_enabled_high_chroma_pixels"], 0)
        self.assertEqual(pixels["finish_enabled_saturated_primary_pixels"], 0)

    def test_timing_dependent_severity_is_explicit(self) -> None:
        self.assertTrue(self.report["pixel_results"]["severity_is_timing_dependent"])
        self.assertFalse(
            self.report["finding"]["finish_disabled_reproduces_wp1025_full_severity"]
        )

    def test_cpu_instrumentation_confound_remains_explicit(self) -> None:
        confound = self.report["remaining_instrumentation_confound"]
        self.assertTrue(confound["finish_enabled_pre_draw_stdout_record"])
        self.assertFalse(confound["finish_disabled_equivalent_stdout_record"])
        self.assertFalse(confound["cpu_timing_is_exactly_matched"])
        self.assertTrue(self.report["finding"]["equal_instrumentation_ab_pending"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.formal["finish_before_first_a8_cloud_draw_is_causal_candidate"])
        self.assertFalse(self.formal["production_repair_selected"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1029")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
