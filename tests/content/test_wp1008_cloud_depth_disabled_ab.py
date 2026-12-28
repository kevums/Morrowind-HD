from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1008CloudDepthDisabledAbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads((ROOT / "reports/runtime/wp1008-cloud-depth-disabled-ab-rpcs3-0001/cloud-depth-disabled-ab-verification.json").read_text(encoding="utf-8"))
        cls.report = json.loads((ROOT / "reports/renderer/wp1008-same-submit-cloud-depth-disabled-pixel-ab.json").read_text(encoding="utf-8"))
        cls.stage = json.loads((ROOT / "artifacts/diagnostics/wp1008-owned-goty-cloud-depth-disabled-ab-rpcs3-v1/result.json").read_text(encoding="utf-8"))
        cls.audit = json.loads((ROOT / "reports/dependencies/wp1008-product-requirements-audit.json").read_text(encoding="utf-8"))

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual((self.verification["checks_passed"], self.verification["checks_total"]), (11, 11))
        self.assertEqual(self.verification["classification"], "same_submit_depth_disable_changes_full_frame_cloud_pixels")

    def test_depth_disable_changes_attributable_pixels(self) -> None:
        contract = self.verification["same_submit_contract"]
        pixels = self.verification["pixel_comparison"]
        self.assertTrue(contract["same_packet"])
        self.assertEqual(contract["culling"], "disabled_for_both")
        self.assertEqual(contract["control_depth"], "enabled_lequal")
        self.assertEqual(contract["variant_depth"], "disabled")
        self.assertEqual(pixels["changed_pixels"], 306280)
        self.assertEqual(pixels["difference_bounds"], [0, 0, 1279, 266])
        self.assertGreater(pixels["maximum_channel_delta"], 0)

    def test_depth_is_causal_but_repair_is_not_overclaimed(self) -> None:
        finding = self.report["finding"]
        self.assertTrue(finding["depth_disable_changes_cloud_pixels"])
        self.assertTrue(finding["cloud_pass_framebuffer_contribution_proved"])
        self.assertTrue(finding["active_depth_path_is_causal_blocker"])
        self.assertEqual(finding["depth_disable_is_source_correct_production_repair"], "not_yet_proved")
        self.assertFalse(self.report["claims"]["correct_cloud_pixels"])
        self.assertFalse(self.report["claims"]["physical_ps3_rendering"])

    def test_stage_is_release_disabled_and_excludes_prior_variants(self) -> None:
        sentinels = set(self.stage["enabled_sentinels"])
        self.assertIn("wp1008-cloud-depth-disabled-ab.enabled", sentinels)
        self.assertNotIn("wp1007-cloud-cull-disabled-ab.enabled", sentinels)
        self.assertFalse(self.stage["cloud_depth_disabled_ab_both_cull_enabled"])
        self.assertFalse(self.stage["cloud_depth_disabled_ab_variant_depth_enabled"])
        self.assertFalse(self.stage["production_behavior_changed"])

    def test_audit_selects_source_depth_contract_without_hardware(self) -> None:
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1009")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["hardware_boundary"]["wp1008_hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
