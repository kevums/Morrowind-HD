from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1022CloudProductionAlphaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1022-cloud-production-alpha.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1022-cloud-production-alpha-rpcs3-0002/cloud-production-alpha-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1022-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.render_device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )

    def test_rejected_v1_boundary_is_explicit(self) -> None:
        rejected = self.report["rejected_run"]
        self.assertFalse(rejected["accepted_as_alpha_evidence"])
        self.assertEqual(rejected["pre_unique_high_bytes"], [255])
        self.assertEqual(rejected["post_unique_high_bytes"], [255])
        self.assertIn("X8R8G8B8", rejected["reason"])

    def test_surface_override_is_sentinel_only(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertEqual(boundary["production_default_surface"], "X8R8G8B8")
        self.assertFalse(boundary["production_behavior_changed"])
        self.assertIn("wp1022MainDisplaySurface", self.render_device)
        self.assertIn("GCM_SURFACE_A8R8G8B8", self.render_device)
        self.assertIn("GCM_SURFACE_X8R8G8B8", self.render_device)

    def test_alpha_zero_control_is_valid(self) -> None:
        control = self.report["pixel_results"]["alpha_zero_control"]
        self.assertEqual(control["unique_alpha_values"], [0])
        self.assertTrue(control["rgb_bit_identical"])
        self.assertEqual(control["pixels"], 921600)

    def test_production_sky_alpha_is_material(self) -> None:
        alpha = self.report["pixel_results"]["production_alpha"]
        self.assertEqual(alpha["changed_pixels"], 384463)
        self.assertEqual(alpha["minimum"], 0)
        self.assertEqual(alpha["maximum"], 255)
        self.assertEqual(alpha["unique_values"], 256)
        self.assertTrue(self.report["finding"]["production_sky_writes_material_alpha"])
        self.assertFalse(self.report["finding"]["missing_or_constant_sky_alpha_hypothesis"])

    def test_rgb_alpha_coverage_corresponds(self) -> None:
        coverage = self.report["pixel_results"]["coverage"]
        self.assertEqual(coverage["intersection_pixels"], 384463)
        self.assertEqual(coverage["rgb_only_zero_alpha_pixels"], 1322)
        self.assertEqual(coverage["alpha_only_pixels"], 0)
        self.assertTrue(coverage["alpha_is_strict_subset_of_rgb"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 16)
        self.assertEqual(self.formal["checks_total"], 16)
        self.assertEqual(
            self.formal["classification"],
            "production_sky_writes_material_full_range_alpha",
        )

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1023")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
