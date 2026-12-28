from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1027CloudFinishOnlyA8Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1027-cloud-finish-only-a8.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1027-cloud-finish-only-a8-rpcs3-0001/cloud-finish-only-a8-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1027-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_boundary_is_one_finish_then_the_ordinary_draw(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertTrue(boundary["finish_before_draw"])
        self.assertEqual(boundary["finish_count"], 1)
        self.assertTrue(boundary["ordinary_production_draw"])

    def test_boundary_has_no_transfer_or_readback(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertFalse(boundary["transfer"])
        self.assertFalse(boundary["readback"])
        self.assertFalse(boundary["clear"])
        self.assertFalse(boundary["duplicate_draw"])
        self.assertFalse(boundary["render_state_changed"])

    def test_source_places_finish_immediately_before_draw(self) -> None:
        expected = (
            "rsxFinish(mContext, mRetirementFinishReference++);\n"
            "            }\n"
            "            drawSky();"
        )
        self.assertIn(expected, self.backend)

    def test_finish_only_suppresses_the_prior_signature(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["wp1025_a8_high_chroma_pixels"], 22291)
        self.assertEqual(pixels["wp1025_a8_saturated_primary_pixels"], 2255)
        self.assertEqual(pixels["wp1027_high_chroma_pixels"], 0)
        self.assertEqual(pixels["wp1027_saturated_primary_pixels"], 0)

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertTrue(self.formal["finish_only_sufficient_in_accepted_run"])

    def test_same_binary_control_remains_pending(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["same_binary_disabled_control_pending"])
        self.assertFalse(finding["causal_repair_certified"])
        self.assertFalse(finding["a8_production_repair_selected"])

    def test_route_pass_does_not_claim_correct_rendering(self) -> None:
        self.assertFalse(self.report["claims"]["visually_correct_clouds"])
        self.assertFalse(self.report["claims"]["correct_exterior_rendering"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1028")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
