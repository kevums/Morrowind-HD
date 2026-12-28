from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class Wp1007CloudCullDisabledAbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.verification = json.loads(
            (ROOT / "reports/runtime/wp1007-cloud-cull-disabled-ab-rpcs3-0001/cloud-cull-disabled-ab-verification.json").read_text(encoding="utf-8")
        )
        cls.report = json.loads(
            (ROOT / "reports/renderer/wp1007-same-submit-cloud-cull-disabled-pixel-ab.json").read_text(encoding="utf-8")
        )
        cls.stage = json.loads(
            (ROOT / "artifacts/diagnostics/wp1007-owned-goty-cloud-cull-disabled-ab-rpcs3-v1/result.json").read_text(encoding="utf-8")
        )
        cls.audit = json.loads(
            (ROOT / "reports/dependencies/wp1007-product-requirements-audit.json").read_text(encoding="utf-8")
        )
        cls.backend = (ROOT / "platform/ps3/rsx/RsxNativeWorldBackend.cpp").read_text(encoding="utf-8")

    def test_formal_verifier_passes(self) -> None:
        self.assertTrue(self.verification["passed"])
        self.assertEqual(self.verification["checks_passed"], 11)
        self.assertEqual(self.verification["checks_total"], 11)
        self.assertEqual(self.verification["classification"], "same_submit_cull_disable_changes_zero_full_frame_pixels")

    def test_cull_disabled_pair_is_exact_and_unchanged(self) -> None:
        contract = self.verification["same_submit_contract"]
        pixels = self.verification["pixel_comparison"]
        self.assertTrue(contract["same_packet"])
        self.assertEqual(contract["control_cull"], "back")
        self.assertEqual(contract["variant_cull"], "disabled")
        self.assertEqual(contract["control_fnv1a64"], "247b14b0b1fade39")
        self.assertEqual(contract["control_fnv1a64"], contract["variant_fnv1a64"])
        self.assertEqual(pixels["total_pixels"], 921600)
        self.assertEqual(pixels["changed_pixels"], 0)

    def test_result_is_not_overclaimed(self) -> None:
        finding = self.report["finding"]
        self.assertFalse(finding["cull_disable_changes_full_frame_pixels"])
        self.assertTrue(finding["cull_disable_only_production_repair_rejected"])
        self.assertFalse(finding["cloud_framebuffer_contribution_proved"])
        self.assertFalse(self.report["claims"]["correct_cloud_pixels"])
        self.assertFalse(self.verification["physical_ps3_evidence"])

    def test_stage_and_backend_bound_only_cull_enable(self) -> None:
        sentinels = set(self.stage["enabled_sentinels"])
        self.assertIn("wp1007-cloud-cull-disabled-ab.enabled", sentinels)
        self.assertNotIn("wp1006-cloud-frozen-pixel-ab.enabled", sentinels)
        self.assertFalse(self.stage["cloud_cull_disabled_ab_variant_cull_enabled"])
        self.assertIn("control_cull_enabled=1", self.backend)
        self.assertIn("variant_cull_enabled=0", self.backend)
        self.assertFalse(self.stage["production_behavior_changed"])

    def test_audit_selects_depth_ab_without_hardware(self) -> None:
        self.assertEqual(len(self.audit["audit"]), 25)
        self.assertEqual(self.audit["next_work"]["work_package"], "WP-1008")
        self.assertFalse(self.audit["next_work"]["hardware_test_required"])
        self.assertFalse(self.report["hardware_boundary"]["wp1007_hardware_package_created"])


if __name__ == "__main__":
    unittest.main()
