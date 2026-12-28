from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1026CloudPassiveA8Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1026-cloud-passive-a8.json").read_text(
                encoding="utf-8"
            )
        )
        cls.formal = json.loads(
            (
                ROOT
                / "reports/runtime/wp1026-cloud-passive-a8-rpcs3-0001/cloud-passive-a8-verification.json"
            ).read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1026-product-requirements-audit.json").read_text(
                encoding="utf-8"
            )
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(
            encoding="utf-8"
        )

    def test_boundary_keeps_the_one_ordinary_draw(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertTrue(boundary["ordinary_production_draw"])
        self.assertFalse(boundary["duplicate_draw"])
        self.assertFalse(boundary["render_state_changed"])

    def test_cloud_delta_is_exactly_one_level(self) -> None:
        delta = self.report["pixel_results"]["pre_to_post"]
        self.assertEqual(delta["changed_pixels"], 5344)
        self.assertEqual(delta["difference_bounds"], [0, 0, 1279, 46])
        self.assertEqual(delta["maximum_channel_delta"], 1)
        self.assertEqual(delta["delta_palette"], {"0,-1,-1": 5344})

    def test_prior_corruption_is_not_reproduced(self) -> None:
        pixels = self.report["pixel_results"]
        self.assertEqual(pixels["pre_high_chroma_pixels"], 0)
        self.assertEqual(pixels["post_high_chroma_pixels"], 0)
        self.assertEqual(pixels["final_high_chroma_pixels"], 0)
        self.assertFalse(self.report["finding"]["wp1025_corruption_reproduced"])

    def test_capture_contains_transfer_and_finish_barriers(self) -> None:
        boundary = self.report["diagnostic_boundary"]
        self.assertEqual(boundary["capture_bands_per_frame"], 4)
        self.assertIn("rsxSetTransferImage(context", self.backend)
        self.assertIn("rsxFinish(context, finishReference++)", self.backend)

    def test_capture_is_not_observationally_neutral(self) -> None:
        finding = self.report["finding"]
        self.assertFalse(finding["passive_readback_is_observationally_neutral"])
        self.assertFalse(finding["ordinary_cloud_draw_localized_as_corruption_source"])
        self.assertTrue(finding["synchronization_or_transfer_sensitivity_exposed"])

    def test_formal_runtime_evidence_is_exact(self) -> None:
        self.assertTrue(self.formal["passed"])
        self.assertEqual(self.formal["checks_passed"], 13)
        self.assertEqual(self.formal["checks_total"], 13)
        self.assertEqual(
            self.formal["classification"],
            "passive_readback_run_suppresses_wp1025_corruption_localization_perturbed",
        )

    def test_a8_remains_rejected(self) -> None:
        self.assertFalse(self.report["finding"]["a8_production_repair_selected"])
        self.assertFalse(self.report["claims"]["correct_exterior_rendering"])

    def test_product_and_physical_gates_remain_open(self) -> None:
        self.assertFalse(self.audit["completion_claimed"])
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1027")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["claims"]["single_player_physical_visible_world"])
        self.assertFalse(self.report["claims"]["tes3mp_physical_visible_world"])
        self.assertFalse(self.report["rpcs3_is_physical_ps3_evidence"])


if __name__ == "__main__":
    unittest.main()
