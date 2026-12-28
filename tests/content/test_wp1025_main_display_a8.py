from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1025MainDisplayA8Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1025-main-display-a8.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1025-main-display-a8-rpcs3-0001/main-display-a8-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1025-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.render_device = (ROOT / "platform/ps3/rsx/RsxRenderDevice.cpp").read_text(
            encoding="utf-8"
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_matched_boundary_has_no_injected_cloud_work(self) -> None:
        boundary = self.report["matched_boundary"]
        self.assertTrue(boundary["same_cell_artifact"])
        self.assertEqual(boundary["stage_sentinel_difference"], ["wp1025-main-display-a8.enabled"])
        self.assertFalse(boundary["diagnostic_cloud_draw"])
        self.assertFalse(boundary["diagnostic_cloud_clear"])
        self.assertFalse(boundary["diagnostic_cloud_submission_readback"])

    def test_surface_selector_is_render_device_only(self) -> None:
        self.assertIn("wp1025-main-display-a8.enabled", self.render_device)
        self.assertIn("surface_scope=main_display_only", self.render_device)
        self.assertNotIn("wp1025-main-display-a8.enabled", self.backend)

    def test_both_ordinary_routes_pass(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["ordinary_x8_route_passes"])
        self.assertTrue(finding["ordinary_a8_route_passes"])

    def test_frame_difference_is_material(self) -> None:
        delta = self.report["pixel_results"]["frame_delta"]
        self.assertEqual(delta["changed_pixels"], 912416)
        self.assertEqual(delta["difference_bounds"], [0, 0, 1279, 719])
        self.assertEqual(delta["maximum_channel_delta"], 233)

    def test_a8_high_chroma_corruption_is_objective(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["x8_high_chroma_pixels"], 0)
        self.assertEqual(pixels["a8_high_chroma_pixels"], 22291)
        self.assertEqual(pixels["a8_high_chroma_bounds"], [0, 1, 1023, 133])
        self.assertEqual(pixels["x8_saturated_primary_pixels"], 0)
        self.assertEqual(pixels["a8_saturated_primary_pixels"], 2255)

    def test_a8_is_not_selected_as_production_repair(self) -> None:
        finding = self.report["finding"]
        self.assertFalse(finding["ordinary_a8_frame_acceptable"])
        self.assertTrue(finding["ordinary_a8_exposes_top_scanline_corruption"])
        self.assertFalse(finding["production_repair_selected"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 11)
        self.assertEqual(self.formal["checks_total"], 11)
        self.assertFalse(self.formal["production_repair_selected"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1026")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
